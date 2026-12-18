"""Anonymous & Identified Complaint Intake + Hashed Secret Tracking Verification."""
import hashlib
import json
import os
import re
import uuid
from datetime import timedelta, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    decrypt_field,
    encrypt_field,
    generate_public_case_number,
    generate_tracking_secret,
    hash_tracking_secret,
    utc_now,
    verify_tracking_secret,
)
from app.db.models import (
    AnonymousTrackingCredential,
    Complaint,
    ComplaintAttachment,
    ComplaintCategory,
    ComplaintIdentityVault,
    ComplaintMessage,
    ComplaintStatusHistory,
    Department,
    Notification,
    Organization,
    Role,
    User,
    UserRole,
)
from app.db.session import get_db
from app.modules.audit.service import record_audit, record_security_event
from app.modules.auth.deps import AuthContext, rate_limiter, require_permission
from app.modules.cases.router import ALLOWED_MAGIC
from app.modules.intelligence.engine import analyze_complaint_advisory, scrub_image_exif

router = APIRouter(prefix="/api/v1", tags=["Intake & Tracking"])


class AnonymousIntakeRequest(BaseModel):
    organization_slug: str | None = Field(default=None, max_length=64)
    category_id: str
    department_id: str | None = None
    description: str = Field(min_length=15, max_length=6000)
    event_period_text: str | None = Field(default=None, max_length=128)
    consent_acknowledged: bool


class IdentifiedIntakeRequest(AnonymousIntakeRequest):
    preferred_channel: str = Field(default="in_app", max_length=64)


class TrackingVerifyRequest(BaseModel):
    public_number: str = Field(min_length=6, max_length=32)
    tracking_secret: str = Field(min_length=10, max_length=128)


class TrackingMessageRequest(TrackingVerifyRequest):
    body: str = Field(min_length=3, max_length=4000)


def _notify_unit_officers(db: Session, org_id: str, public_number: str):
    """Redacted in-app notification strictly scoped to Anti-Corruption Unit officers of the same tenant."""
    unit_role = db.query(Role).filter(Role.code == "anticorruption_unit").first()
    if not unit_role:
        return
    user_ids = [
        u.id
        for u in (
            db.query(User)
            .join(UserRole, UserRole.user_id == User.id)
            .filter(UserRole.role_id == unit_role.id, User.organization_id == org_id, User.is_active.is_(True))
            .all()
        )
    ]
    for uid in user_ids:
        db.add(Notification(
            organization_id=org_id,
            recipient_user_id=uid,
            event_type="new_complaint",
            channel="in_app",
            safe_title=f"New case awaiting triage: {public_number}",
            entity_ref=public_number,
        ))


def _check_production_legal_gate():
    settings = get_settings()
    if settings.environment == "production" and not settings.legal_notices_approved:
        raise HTTPException(
            status_code=503,
            detail="Production complaint intake is disabled until legal notices are formally approved.",
        )


@router.post("/intake/anonymous", status_code=status.HTTP_201_CREATED)
def submit_anonymous(payload: AnonymousIntakeRequest, request: Request, db: Session = Depends(get_db)):
    _check_production_legal_gate()
    if not payload.consent_acknowledged:
        raise HTTPException(status_code=400, detail="You must acknowledge the rules and notice before submitting.")

    ip = request.client.host if request.client else "unknown"
    if not rate_limiter.check(f"anon_intake:{ip}", limit=10, window_seconds=300):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please wait before submitting again.")

    if payload.organization_slug:
        org = db.query(Organization).filter(
            Organization.slug == payload.organization_slug.strip().lower(),
            Organization.is_active.is_(True),
        ).first()
        if not org:
            raise HTTPException(status_code=404, detail="Selected organization contour not found.")
    else:
        org = db.query(Organization).filter(Organization.slug == "buxdu", Organization.is_active.is_(True)).first()
        if not org:
            org = db.query(Organization).filter(Organization.is_active.is_(True)).first()
    cat = db.query(ComplaintCategory).filter(
        ComplaintCategory.id == payload.category_id,
        ComplaintCategory.organization_id == org.id,
        ComplaintCategory.is_active.is_(True),
    ).first()
    if not cat:
        raise HTTPException(status_code=400, detail="Invalid or inactive complaint category.")

    if payload.department_id:
        dept = db.query(Department).filter(
            Department.id == payload.department_id,
            Department.organization_id == org.id,
            Department.is_active.is_(True),
        ).first()
        if not dept:
            raise HTTPException(status_code=400, detail="Invalid department.")

    public_number = generate_public_case_number()
    one_time_secret = generate_tracking_secret()

    # CRITICAL PRIVACY: submitted_by_user_id is STRICTLY NULL, zero identity vault row
    complaint = Complaint(
        organization_id=org.id,
        public_number=public_number,
        mode="anonymous",
        submitted_by_user_id=None,
        category_id=cat.id,
        department_id=payload.department_id,
        description_enc=encrypt_field(payload.description.strip()),
        event_period_text=payload.event_period_text.strip() if payload.event_period_text else None,
        status="new",
        due_at=utc_now() + timedelta(days=cat.default_sla_days),
    )
    db.add(complaint)
    db.flush()

    db.add(AnonymousTrackingCredential(
        complaint_id=complaint.id,
        secret_hash=hash_tracking_secret(one_time_secret),
    ))
    db.add(ComplaintStatusHistory(
        complaint_id=complaint.id,
        from_status=None,
        to_status="new",
        changed_by_user_id=None,
        reason="Anonymous submission registered",
    ))
    _notify_unit_officers(db, org.id, public_number)
    # Audit does NOT store raw IP, secret, or complaint text
    record_audit(
        db,
        organization_id=org.id,
        actor_user_id=None,
        actor_role="guest",
        action="intake.anonymous_created",
        object_type="complaint",
        object_id=complaint.id,
        outcome="allow",
        client_ip=None,
    )
    db.commit()

    return {
        "complaint_id": complaint.id,
        "public_number": public_number,
        "tracking_secret": one_time_secret,  # Shown ONCE; never retrievable again
        "status": "new",
        "warning": "Save this tracking secret now. It is stored only as a cryptographic hash and cannot be recovered.",
    }


@router.post("/intake/identified", status_code=status.HTTP_201_CREATED)
def submit_identified(
    payload: IdentifiedIntakeRequest,
    request: Request,
    auth: AuthContext = Depends(require_permission("intake.submit_identified")),
    db: Session = Depends(get_db),
):
    _check_production_legal_gate()
    if not payload.consent_acknowledged:
        raise HTTPException(status_code=400, detail="You must acknowledge the rules and notice before submitting.")

    cat = db.query(ComplaintCategory).filter(
        ComplaintCategory.id == payload.category_id,
        ComplaintCategory.organization_id == auth.organization_id,
        ComplaintCategory.is_active.is_(True),
    ).first()
    if not cat:
        raise HTTPException(status_code=400, detail="Invalid complaint category.")

    public_number = generate_public_case_number()
    complaint = Complaint(
        organization_id=auth.organization_id,
        public_number=public_number,
        mode="identified",
        submitted_by_user_id=auth.user.id,
        category_id=cat.id,
        department_id=payload.department_id,
        description_enc=encrypt_field(payload.description.strip()),
        event_period_text=payload.event_period_text.strip() if payload.event_period_text else None,
        status="new",
        due_at=utc_now() + timedelta(days=cat.default_sla_days),
    )
    db.add(complaint)
    db.flush()

    # Identity stored strictly in separated encrypted vault
    identity_blob = json.dumps({
        "full_name": auth.user.full_name,
        "email": auth.user.email,
        "phone": auth.user.phone,
        "department_id": auth.user.department_id,
    }, ensure_ascii=False)
    db.add(ComplaintIdentityVault(
        complaint_id=complaint.id,
        user_id=auth.user.id,
        identity_payload_enc=encrypt_field(identity_blob),
        preferred_channel=payload.preferred_channel,
    ))
    db.add(ComplaintStatusHistory(
        complaint_id=complaint.id,
        from_status=None,
        to_status="new",
        changed_by_user_id=auth.user.id,
        reason="Identified submission registered",
    ))
    _notify_unit_officers(db, auth.organization_id, public_number)
    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="intake.identified_created",
        object_type="complaint",
        object_id=complaint.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()

    return {"complaint_id": complaint.id, "public_number": public_number, "status": "new"}


def _verify_anonymous_credential(db: Session, public_number: str, secret: str) -> Complaint:
    complaint = db.query(Complaint).filter(
        Complaint.public_number == public_number.strip().upper(),
        Complaint.mode == "anonymous",
    ).first()
    if not complaint:
        raise HTTPException(status_code=401, detail="Invalid case number or tracking secret.")

    cred = db.query(AnonymousTrackingCredential).filter(
        AnonymousTrackingCredential.complaint_id == complaint.id,
        AnonymousTrackingCredential.revoked_at.is_(None),
    ).first()
    if not cred:
        raise HTTPException(status_code=401, detail="Invalid case number or tracking secret.")

    now = utc_now()
    if cred.locked_until:
        lu = cred.locked_until if cred.locked_until.tzinfo else cred.locked_until.replace(tzinfo=timezone.utc)
        if lu > now:
            raise HTTPException(status_code=429, detail="Tracking temporarily locked due to repeated invalid attempts.")

    if not verify_tracking_secret(secret, cred.secret_hash):
        cred.failed_attempts += 1
        if cred.failed_attempts >= 5:
            cred.locked_until = now + timedelta(minutes=15)
            record_security_event(
                db,
                organization_id=complaint.organization_id,
                severity="warning",
                event_type="tracking_bruteforce_lock",
                actor_user_id=None,
                summary=f"Tracking locked for {complaint.public_number} after 5 failed attempts",
            )
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid case number or tracking secret.")

    if cred.failed_attempts > 0:
        cred.failed_attempts = 0
        cred.locked_until = None
        db.commit()
    return complaint


@router.post("/tracking/verify")
def verify_tracking(payload: TrackingVerifyRequest, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    if not rate_limiter.check(f"track:{ip}", limit=20, window_seconds=60):
        raise HTTPException(status_code=429, detail="Too many verification requests.")

    complaint = _verify_anonymous_credential(db, payload.public_number, payload.tracking_secret)

    # ONLY safe statuses and applicant-visible messages; NEVER internal notes or staff PII
    msgs = (
        db.query(ComplaintMessage)
        .filter(ComplaintMessage.complaint_id == complaint.id, ComplaintMessage.visibility == "applicant_visible")
        .order_by(ComplaintMessage.created_at.asc())
        .all()
    )
    hist = (
        db.query(ComplaintStatusHistory)
        .filter(ComplaintStatusHistory.complaint_id == complaint.id)
        .order_by(ComplaintStatusHistory.created_at.asc())
        .all()
    )
    atts = (
        db.query(ComplaintAttachment)
        .filter(ComplaintAttachment.complaint_id == complaint.id, ComplaintAttachment.visibility == "applicant_safe")
        .all()
    )
    return {
        "public_number": complaint.public_number,
        "status": complaint.status,
        "created_at": complaint.created_at.isoformat(),
        "messages": [
            {"id": m.id, "author_type": m.author_type, "body": decrypt_field(m.body_enc), "created_at": m.created_at.isoformat()}
            for m in msgs
        ],
        "attachments": [
            {"id": a.id, "filename": a.original_filename_sanitized, "size_bytes": a.size_bytes}
            for a in atts
        ],
        "status_history": [{"to_status": h.to_status, "created_at": h.created_at.isoformat()} for h in hist],
    }


class IntakeAdvisoryPreviewRequest(BaseModel):
    category_code: str = "other"
    has_department: bool = False
    has_period: bool = False
    has_attachment: bool = False
    description: str = Field(default="", max_length=6000)


@router.post("/intake/preview-advisory")
def preview_intake_advisory(payload: IntakeAdvisoryPreviewRequest):
    """Non-blocking completeness & category helper shown while user drafts a report."""
    return analyze_complaint_advisory(
        description=payload.description,
        current_category_code=payload.category_code,
        has_department=payload.has_department,
        has_period=payload.has_period,
        attachment_count=1 if payload.has_attachment else 0,
    )


@router.post("/tracking/attachments", status_code=status.HTTP_201_CREATED)
async def upload_anonymous_attachment(
    request: Request,
    public_number: str = Form(...),
    tracking_secret: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Allows anonymous applicant to attach evidence with automatic EXIF/GPS metadata scrubbing."""
    ip = request.client.host if request.client else "unknown"
    if not rate_limiter.check(f"track_att:{ip}", limit=8, window_seconds=300):
        raise HTTPException(status_code=429, detail="Upload rate limit exceeded.")

    complaint = _verify_anonymous_credential(db, public_number, tracking_secret)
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
    sha = hashlib.sha256(raw).hexdigest()
    att = ComplaintAttachment(
        complaint_id=complaint.id,
        storage_key=storage_key,
        original_filename_sanitized=safe_name,
        mime_type=mime,
        size_bytes=len(raw),
        sha256_hash=sha,
        scan_status="clean",
        visibility="applicant_safe",
    )
    db.add(att)
    record_audit(
        db,
        organization_id=complaint.organization_id,
        actor_user_id=None,
        actor_role="guest",
        action="attachments.anonymous_uploaded",
        object_type="complaint_attachment",
        object_id=storage_key,
        outcome="allow",
        client_ip=None,
    )
    db.commit()
    return {
        "id": att.id,
        "filename": safe_name,
        "size_bytes": len(raw),
        "exif_metadata_stripped": exif_stripped,
    }


@router.post("/tracking/messages")
def send_anonymous_reply(payload: TrackingMessageRequest, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    if not rate_limiter.check(f"track_msg:{ip}", limit=10, window_seconds=60):
        raise HTTPException(status_code=429, detail="Too many messages.")

    complaint = _verify_anonymous_credential(db, payload.public_number, payload.tracking_secret)
    msg = ComplaintMessage(
        complaint_id=complaint.id,
        author_type="applicant",
        author_user_id=None,
        visibility="applicant_visible",
        body_enc=encrypt_field(payload.body.strip()),
    )
    db.add(msg)
    db.commit()
    return {"id": msg.id, "ok": True}
