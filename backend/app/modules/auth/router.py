"""Authentication, MFA (TOTP), Personal Cabinet, and Redacted Notifications router."""
import hashlib
import os
import re
import uuid
from datetime import timedelta
from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    decrypt_field,
    generate_session_token,
    hash_password,
    hash_session_token,
    utc_now,
    verify_password,
    verify_totp_code,
)
from app.db.models import (
    Complaint,
    ComplaintCategory,
    ComplaintMessage,
    ComplaintStatusHistory,
    Notification,
    Role,
    User,
    UserRole,
    UserSession,
)
from app.db.session import get_db
from app.modules.audit.service import record_audit, record_security_event
from app.modules.auth.deps import AuthContext, get_current_auth, rate_limiter, require_permission

router = APIRouter(prefix="/api/v1", tags=["Auth & Cabinet"])


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class MfaVerifyRequest(BaseModel):
    pending_token: str = Field(min_length=16, max_length=256)
    code: str = Field(min_length=6, max_length=8)


class ApplicantReplyRequest(BaseModel):
    body: str = Field(min_length=3, max_length=4000)


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=12, max_length=128)


def _set_session_cookie(response: Response, raw_token: str):
    settings = get_settings()
    response.set_cookie(
        key="uacp_session",
        value=raw_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=8 * 3600,
        path="/",
    )
    # Non-HttpOnly CSRF token cookie paired with X-CSRF-Token header (double-submit pattern)
    response.set_cookie(
        key="uacp_csrf",
        value=generate_session_token()[:32],
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=8 * 3600,
        path="/",
    )


@router.post("/auth/login")
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    if not rate_limiter.check(f"login:{ip}", limit=15, window_seconds=60):
        raise HTTPException(status_code=429, detail="Too many login attempts. Please wait.")

    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        if user:
            record_security_event(
                db,
                organization_id=user.organization_id,
                severity="warning",
                event_type="failed_login",
                actor_user_id=user.id,
                summary="Failed password verification",
            )
            db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    roles = (
        db.query(Role)
        .join(UserRole, UserRole.role_id == Role.id)
        .filter(UserRole.user_id == user.id)
        .all()
    )
    role_codes = sorted(r.code for r in roles)
    needs_mfa = any(r.requires_mfa for r in roles) or user.mfa_enabled

    raw_token = generate_session_token()
    sess = UserSession(
        user_id=user.id,
        token_hash=hash_session_token(raw_token),
        mfa_verified=not needs_mfa,
        expires_at=utc_now() + timedelta(hours=8),
    )
    db.add(sess)
    record_audit(
        db,
        organization_id=user.organization_id,
        actor_user_id=user.id,
        actor_role=",".join(role_codes),
        action="auth.login_mfa_pending" if needs_mfa else "auth.login_success",
        object_type="session",
        object_id=sess.id or "new",
        outcome="allow",
        client_ip=ip,
    )
    db.commit()

    if needs_mfa:
        resp_body: dict = {"mfa_required": True, "pending_token": raw_token, "roles": role_codes}
        if get_settings().environment == "development" and user.mfa_secret_enc:
            import pyotp
            resp_body["dev_totp_code"] = pyotp.TOTP(decrypt_field(user.mfa_secret_enc)).now()
        return resp_body

    _set_session_cookie(response, raw_token)
    return {"mfa_required": False, "access_token": raw_token, "roles": role_codes}


@router.post("/auth/mfa/verify")
def verify_mfa(payload: MfaVerifyRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    if not rate_limiter.check(f"mfa:{ip}", limit=10, window_seconds=60):
        raise HTTPException(status_code=429, detail="Too many MFA attempts. Please wait.")

    token_h = hash_session_token(payload.pending_token)
    sess = db.query(UserSession).filter(UserSession.token_hash == token_h, UserSession.revoked_at.is_(None)).first()
    if not sess:
        raise HTTPException(status_code=401, detail="Invalid or expired MFA session.")

    user = db.query(User).filter(User.id == sess.user_id, User.is_active.is_(True)).first()
    if not user or not user.mfa_secret_enc:
        raise HTTPException(status_code=400, detail="MFA is not configured for this account.")

    secret_b32 = decrypt_field(user.mfa_secret_enc)
    if not verify_totp_code(secret_b32, payload.code):
        record_security_event(
            db,
            organization_id=user.organization_id,
            severity="warning",
            event_type="mfa_failed",
            actor_user_id=user.id,
            summary="Invalid TOTP MFA code submitted",
        )
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid MFA code.")

    sess.mfa_verified = True
    record_audit(
        db,
        organization_id=user.organization_id,
        actor_user_id=user.id,
        actor_role="privileged",
        action="auth.mfa_verified",
        object_type="session",
        object_id=sess.id,
        outcome="allow",
        client_ip=ip,
    )
    db.commit()

    _set_session_cookie(response, payload.pending_token)
    return {"verified": True, "access_token": payload.pending_token}


@router.post("/auth/logout")
def logout(request: Request, response: Response, auth: AuthContext = Depends(get_current_auth), db: Session = Depends(get_db)):
    sess = db.query(UserSession).filter(UserSession.id == auth.session_id).first()
    if sess:
        sess.revoked_at = utc_now()
    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="auth.logout",
        object_type="session",
        object_id=auth.session_id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()
    response.delete_cookie("uacp_session", path="/")
    response.delete_cookie("uacp_csrf", path="/")
    return {"ok": True}


@router.get("/auth/session")
def session_status(request: Request, db: Session = Depends(get_db)):
    """Clean 200 session check so unauthenticated page loads never spam 401 in browser DevTools."""
    from app.modules.auth.deps import get_current_auth
    try:
        auth = get_current_auth(
            request=request,
            db=db,
            uacp_session=request.cookies.get("uacp_session"),
            authorization=request.headers.get("authorization"),
        )
        return {
            "authenticated": True,
            "user": {
                "id": auth.user.id,
                "email": auth.user.email,
                "full_name": auth.user.full_name,
                "organization_id": auth.organization_id,
                "department_id": auth.user.department_id,
                "roles": sorted(auth.roles),
                "permissions": sorted(auth.permissions),
                "mfa_enabled": auth.user.mfa_enabled,
            },
        }
    except HTTPException:
        return {"authenticated": False, "user": None}


@router.get("/me")
def get_me(auth: AuthContext = Depends(get_current_auth)):
    return {
        "id": auth.user.id,
        "email": auth.user.email,
        "full_name": auth.user.full_name,
        "organization_id": auth.organization_id,
        "department_id": auth.user.department_id,
        "roles": sorted(auth.roles),
        "permissions": sorted(auth.permissions),
        "mfa_enabled": auth.user.mfa_enabled,
    }


@router.post("/me/password")
def change_password(payload: PasswordChangeRequest, request: Request, auth: AuthContext = Depends(get_current_auth), db: Session = Depends(get_db)):
    if not verify_password(payload.current_password, auth.user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    user = db.query(User).filter(User.id == auth.user.id).first()
    user.password_hash = hash_password(payload.new_password)
    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="auth.password_changed",
        object_type="user",
        object_id=auth.user.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()
    return {"ok": True}


@router.get("/me/complaints")
def my_complaints(auth: AuthContext = Depends(require_permission("cases.read_own")), db: Session = Depends(get_db)):
    rows = (
        db.query(Complaint)
        .filter(
            Complaint.organization_id == auth.organization_id,
            Complaint.mode == "identified",
            Complaint.submitted_by_user_id == auth.user.id,
        )
        .order_by(Complaint.created_at.desc())
        .all()
    )
    cat_map = {c.id: c for c in db.query(ComplaintCategory).filter(ComplaintCategory.organization_id == auth.organization_id).all()}
    return [
        {
            "id": r.id,
            "public_number": r.public_number,
            "status": r.status,
            "category": {
                "id": r.category_id,
                "name_uz": cat_map[r.category_id].name_uz if r.category_id in cat_map else "",
                "name_ru": cat_map[r.category_id].name_ru if r.category_id in cat_map else "",
                "name_en": cat_map[r.category_id].name_en if r.category_id in cat_map else "",
            },
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/me/complaints/{complaint_id}")
def my_complaint_detail(complaint_id: str, auth: AuthContext = Depends(require_permission("cases.read_own")), db: Session = Depends(get_db)):
    row = (
        db.query(Complaint)
        .filter(
            Complaint.id == complaint_id,
            Complaint.organization_id == auth.organization_id,
            Complaint.mode == "identified",
            Complaint.submitted_by_user_id == auth.user.id,
        )
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    msgs = (
        db.query(ComplaintMessage)
        .filter(ComplaintMessage.complaint_id == row.id, ComplaintMessage.visibility == "applicant_visible")
        .order_by(ComplaintMessage.created_at.asc())
        .all()
    )
    hist = (
        db.query(ComplaintStatusHistory)
        .filter(ComplaintStatusHistory.complaint_id == row.id)
        .order_by(ComplaintStatusHistory.created_at.asc())
        .all()
    )
    from app.db.models import ComplaintAttachment
    atts = db.query(ComplaintAttachment).filter(ComplaintAttachment.complaint_id == row.id).all()
    return {
        "id": row.id,
        "public_number": row.public_number,
        "status": row.status,
        "description": decrypt_field(row.description_enc),
        "created_at": row.created_at.isoformat(),
        "messages": [
            {"id": m.id, "author_type": m.author_type, "body": decrypt_field(m.body_enc), "created_at": m.created_at.isoformat()}
            for m in msgs
        ],
        "attachments": [
            {"id": a.id, "filename": a.original_filename_sanitized, "size_bytes": a.size_bytes}
            for a in atts
        ],
        "status_history": [
            {"to_status": h.to_status, "created_at": h.created_at.isoformat()}
            for h in hist
        ],
    }


@router.post("/me/complaints/{complaint_id}/messages")
def reply_my_complaint(
    complaint_id: str,
    payload: ApplicantReplyRequest,
    auth: AuthContext = Depends(require_permission("cases.read_own")),
    db: Session = Depends(get_db),
):
    row = (
        db.query(Complaint)
        .filter(
            Complaint.id == complaint_id,
            Complaint.organization_id == auth.organization_id,
            Complaint.mode == "identified",
            Complaint.submitted_by_user_id == auth.user.id,
        )
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    from app.core.security import encrypt_field
    msg = ComplaintMessage(
        complaint_id=row.id,
        author_type="applicant",
        author_user_id=auth.user.id,
        visibility="applicant_visible",
        body_enc=encrypt_field(payload.body.strip()),
    )
    db.add(msg)
    db.commit()
    return {"id": msg.id, "ok": True}


@router.post("/me/complaints/{complaint_id}/attachments", status_code=status.HTTP_201_CREATED)
async def upload_my_complaint_attachment(
    complaint_id: str,
    file: UploadFile = File(...),
    auth: AuthContext = Depends(require_permission("cases.read_own")),
    db: Session = Depends(get_db),
):
    from app.db.models import ComplaintAttachment
    from app.modules.cases.router import ALLOWED_MAGIC
    from app.modules.intelligence.engine import scrub_image_exif

    row = (
        db.query(Complaint)
        .filter(
            Complaint.id == complaint_id,
            Complaint.organization_id == auth.organization_id,
            Complaint.mode == "identified",
            Complaint.submitted_by_user_id == auth.user.id,
        )
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    settings = get_settings()
    mime = (file.content_type or "").lower()
    if mime not in ALLOWED_MAGIC:
        raise HTTPException(status_code=400, detail="File type not permitted. Allowed: PDF, PNG, JPEG, TXT.")

    raw = await file.read()
    if len(raw) == 0 or len(raw) > settings.max_attachment_bytes:
        raise HTTPException(status_code=400, detail="File size exceeds limit or file is empty.")

    signatures = ALLOWED_MAGIC[mime]
    if signatures and not any(raw.startswith(sig) for sig in signatures):
        raise HTTPException(status_code=400, detail="File content does not match declared MIME type.")

    raw, exif_stripped = scrub_image_exif(raw, mime)
    os.makedirs(settings.storage_dir, exist_ok=True)
    storage_key = str(uuid.uuid4())
    with open(os.path.join(settings.storage_dir, storage_key), "wb") as f:
        f.write(raw)

    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(file.filename or "evidence"))[:180]
    att = ComplaintAttachment(
        complaint_id=row.id,
        storage_key=storage_key,
        original_filename_sanitized=safe_name,
        mime_type=mime,
        size_bytes=len(raw),
        sha256_hash=hashlib.sha256(raw).hexdigest(),
        scan_status="clean",
        visibility="applicant_safe",
    )
    db.add(att)
    db.commit()
    return {"id": att.id, "filename": safe_name, "exif_metadata_stripped": exif_stripped}


@router.get("/me/notifications")
def my_notifications(auth: AuthContext = Depends(get_current_auth), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter(Notification.recipient_user_id == auth.user.id, Notification.organization_id == auth.organization_id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": n.id,
            "event_type": n.event_type,
            "safe_title": n.safe_title,
            "entity_ref": n.entity_ref,
            "read_at": n.read_at.isoformat() if n.read_at else None,
            "created_at": n.created_at.isoformat(),
        }
        for n in rows
    ]


@router.post("/me/notifications/{notif_id}/read")
def mark_notification_read(notif_id: str, auth: AuthContext = Depends(get_current_auth), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.recipient_user_id == auth.user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.read_at = utc_now()
    db.commit()
    return {"ok": True}
