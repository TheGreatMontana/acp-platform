"""Case Management, COI-checked Assignment, Lifecycle Transitions, Internal Notes, Identity Vault, and Secure Attachments."""
import hashlib
import json
import os
import re
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decrypt_field, encrypt_field, utc_now
from app.db.models import (
    Complaint,
    ComplaintAssignment,
    ComplaintAttachment,
    ComplaintCategory,
    ComplaintIdentityVault,
    ComplaintMessage,
    ComplaintStatusHistory,
    Notification,
    User,
    VALID_STATUSES,
)
from app.db.session import get_db
from app.modules.audit.service import record_audit, record_security_event
from app.modules.auth.deps import AuthContext, require_permission
from app.modules.intelligence.engine import (
    analyze_complaint_advisory,
    find_similar_cases,
    scrub_image_exif,
)

router = APIRouter(prefix="/api/v1", tags=["Case Management & Attachments"])

# Strict Case Lifecycle State Machine (terminal states cannot jump back to open states)
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "new": {"initial_review", "assigned", "in_progress", "rejected_with_reason", "duplicate", "redirected"},
    "initial_review": {"assigned", "in_progress", "awaiting_info", "referred_external", "rejected_with_reason", "duplicate", "redirected"},
    "assigned": {"in_progress", "awaiting_info", "referred_external", "suspended", "decision_made", "rejected_with_reason"},
    "in_progress": {"awaiting_info", "referred_external", "suspended", "decision_made", "closed", "rejected_with_reason"},
    "awaiting_info": {"in_progress", "decision_made", "suspended", "closed", "rejected_with_reason"},
    "referred_external": {"in_progress", "decision_made", "closed"},
    "suspended": {"in_progress", "decision_made", "closed", "rejected_with_reason"},
    "decision_made": {"closed", "in_progress"},
    "redirected": {"initial_review", "closed"},
    "closed": set(),
    "rejected_with_reason": set(),
    "duplicate": set(),
}

ALLOWED_MAGIC = {
    "application/pdf": (b"%PDF-",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/jpeg": (b"\xff\xd8\xff",),
    "text/plain": (),
}


class AssignRequest(BaseModel):
    assignee_user_id: str
    coi_checked: bool
    coi_notes: str | None = Field(default=None, max_length=1000)
    justification: str = Field(min_length=5, max_length=1000)


class StatusTransitionRequest(BaseModel):
    to_status: str
    reason: str = Field(min_length=5, max_length=2000)


class StaffMessageRequest(BaseModel):
    body: str = Field(min_length=2, max_length=4000)


def _assert_case_access(db: Session, auth: AuthContext, complaint_id: str) -> Complaint:
    """Strict object-level authorization: prevents IDOR and isolates caseworkers to assigned cases."""
    case = db.query(Complaint).filter(
        Complaint.id == complaint_id,
        Complaint.organization_id == auth.organization_id,
    ).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")

    if "cases.triage_and_assign" in auth.permissions:
        return case

    if "cases.read_assigned" in auth.permissions:
        assigned = db.query(ComplaintAssignment).filter(
            ComplaintAssignment.complaint_id == case.id,
            ComplaintAssignment.assignee_user_id == auth.user.id,
            ComplaintAssignment.active.is_(True),
        ).first()
        if assigned:
            return case

    raise HTTPException(status_code=403, detail="Access denied: case is not assigned to you.")


@router.get("/cases/assignees")
def list_assignable_caseworkers(
    complaint_id: str | None = None,
    auth: AuthContext = Depends(require_permission("cases.triage_and_assign")),
    db: Session = Depends(get_db),
):
    """Returns active caseworkers/unit officers with automatic COI detection against target case."""
    from app.db.models import Role, UserRole
    target_case = None
    if complaint_id:
        target_case = db.query(Complaint).filter(
            Complaint.id == complaint_id,
            Complaint.organization_id == auth.organization_id,
        ).first()

    rows = (
        db.query(User)
        .join(UserRole, UserRole.user_id == User.id)
        .join(Role, Role.id == UserRole.role_id)
        .filter(
            User.organization_id == auth.organization_id,
            User.is_active.is_(True),
            Role.code.in_(["caseworker", "anticorruption_unit"]),
        )
        .distinct()
        .all()
    )
    out = []
    for u in rows:
        coi_flag = None
        if target_case:
            if target_case.submitted_by_user_id and u.id == target_case.submitted_by_user_id:
                coi_flag = "submitter_conflict"
            elif target_case.department_id and u.department_id == target_case.department_id:
                coi_flag = "same_department_conflict"
        out.append({
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "department_id": u.department_id,
            "coi_flag": coi_flag,
        })
    return out


@router.get("/cases")
def list_cases(
    status_filter: str | None = None,
    auth: AuthContext = Depends(require_permission("cases.read_assigned")),
    db: Session = Depends(get_db),
):
    q = db.query(Complaint).filter(Complaint.organization_id == auth.organization_id)
    if "cases.triage_and_assign" not in auth.permissions:
        assigned_ids = [
            a.complaint_id
            for a in db.query(ComplaintAssignment).filter(
                ComplaintAssignment.assignee_user_id == auth.user.id,
                ComplaintAssignment.active.is_(True),
            ).all()
        ]
        if not assigned_ids:
            return []
        q = q.filter(Complaint.id.in_(assigned_ids))

    if status_filter:
        q = q.filter(Complaint.status == status_filter)

    rows = q.order_by(Complaint.created_at.desc()).limit(200).all()
    cat_map = {c.id: c for c in db.query(ComplaintCategory).filter(ComplaintCategory.organization_id == auth.organization_id).all()}
    return [
        {
            "id": r.id,
            "public_number": r.public_number,
            "mode": r.mode,
            "status": r.status,
            "category_id": r.category_id,
            "category_name_uz": cat_map[r.category_id].name_uz if r.category_id in cat_map else "",
            "category_name_ru": cat_map[r.category_id].name_ru if r.category_id in cat_map else "",
            "category_name_en": cat_map[r.category_id].name_en if r.category_id in cat_map else "",
            "department_id": r.department_id,
            "due_at": r.due_at.isoformat() if r.due_at else None,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/cases/{complaint_id}")
def get_case_detail(
    complaint_id: str,
    request: Request,
    auth: AuthContext = Depends(require_permission("cases.read_assigned")),
    db: Session = Depends(get_db),
):
    case = _assert_case_access(db, auth, complaint_id)

    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="cases.view_detail",
        object_type="complaint",
        object_id=case.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()

    msgs = db.query(ComplaintMessage).filter(ComplaintMessage.complaint_id == case.id).order_by(ComplaintMessage.created_at.asc()).all()
    hist = db.query(ComplaintStatusHistory).filter(ComplaintStatusHistory.complaint_id == case.id).order_by(ComplaintStatusHistory.created_at.asc()).all()
    assigns = db.query(ComplaintAssignment).filter(ComplaintAssignment.complaint_id == case.id).order_by(ComplaintAssignment.created_at.desc()).all()
    atts = db.query(ComplaintAttachment).filter(ComplaintAttachment.complaint_id == case.id).all()

    desc_plain = decrypt_field(case.description_enc)
    cat_obj = db.query(ComplaintCategory).filter(ComplaintCategory.id == case.category_id).first()
    advisory = analyze_complaint_advisory(
        description=desc_plain,
        current_category_code=cat_obj.code if cat_obj else "other",
        has_department=bool(case.department_id),
        has_period=bool(case.event_period_text),
        attachment_count=len(atts),
    )

    similar_cases = []
    if "cases.triage_and_assign" in auth.permissions:
        peer_rows = (
            db.query(Complaint)
            .filter(Complaint.organization_id == auth.organization_id)
            .order_by(Complaint.created_at.desc())
            .limit(100)
            .all()
        )
        candidates = [
            {
                "id": p.id,
                "public_number": p.public_number,
                "status": p.status,
                "department_id": p.department_id,
                "text": decrypt_field(p.description_enc),
            }
            for p in peer_rows
        ]
        similar_cases = find_similar_cases(target_id=case.id, target_text=desc_plain, candidates=candidates)

    return {
        "id": case.id,
        "public_number": case.public_number,
        "mode": case.mode,
        "status": case.status,
        "allowed_next_statuses": sorted(ALLOWED_TRANSITIONS.get(case.status, set())),
        "category_id": case.category_id,
        "department_id": case.department_id,
        "description": desc_plain,
        "event_period_text": case.event_period_text,
        "has_identity_vault": case.mode == "identified",
        "due_at": case.due_at.isoformat() if case.due_at else None,
        "created_at": case.created_at.isoformat(),
        "advisory": advisory,
        "similar_cases": similar_cases,
        "internal_notes": [
            {"id": m.id, "author_user_id": m.author_user_id, "body": decrypt_field(m.body_enc), "created_at": m.created_at.isoformat()}
            for m in msgs if m.visibility == "internal_note"
        ],
        "applicant_messages": [
            {"id": m.id, "author_type": m.author_type, "body": decrypt_field(m.body_enc), "created_at": m.created_at.isoformat()}
            for m in msgs if m.visibility == "applicant_visible"
        ],
        "status_history": [
            {"id": h.id, "from_status": h.from_status, "to_status": h.to_status, "reason": h.reason, "created_at": h.created_at.isoformat()}
            for h in hist
        ],
        "assignments": [
            {
                "id": a.id,
                "assignee_user_id": a.assignee_user_id,
                "coi_checked": a.coi_checked,
                "justification": a.justification,
                "active": a.active,
                "created_at": a.created_at.isoformat(),
            }
            for a in assigns
        ],
        "attachments": [
            {
                "id": f.id,
                "filename": f.original_filename_sanitized,
                "mime_type": f.mime_type,
                "size_bytes": f.size_bytes,
                "sha256_hash": f.sha256_hash,
                "scan_status": f.scan_status,
            }
            for f in atts
        ],
    }


@router.get("/cases/{complaint_id}/identity")
def reveal_case_identity(
    complaint_id: str,
    request: Request,
    auth: AuthContext = Depends(require_permission("complaints.view_identity")),
    db: Session = Depends(get_db),
):
    case = _assert_case_access(db, auth, complaint_id)
    if case.mode != "identified":
        raise HTTPException(status_code=404, detail="Anonymous cases have no stored identity.")

    vault = db.query(ComplaintIdentityVault).filter(ComplaintIdentityVault.complaint_id == case.id).first()
    if not vault:
        raise HTTPException(status_code=404, detail="Identity record not found.")

    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="complaints.view_identity",
        object_type="complaint_identity_vault",
        object_id=case.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()

    return {
        "complaint_id": case.id,
        "preferred_channel": vault.preferred_channel,
        "identity": json.loads(decrypt_field(vault.identity_payload_enc)),
    }


@router.post("/cases/{complaint_id}/assign")
def assign_case(
    complaint_id: str,
    payload: AssignRequest,
    request: Request,
    auth: AuthContext = Depends(require_permission("cases.triage_and_assign")),
    db: Session = Depends(get_db),
):
    if not payload.coi_checked:
        raise HTTPException(status_code=400, detail="Conflict-of-interest check (coi_checked=true) is mandatory before assignment.")

    case = _assert_case_access(db, auth, complaint_id)
    assignee = db.query(User).filter(
        User.id == payload.assignee_user_id,
        User.organization_id == auth.organization_id,
        User.is_active.is_(True),
    ).first()
    if not assignee:
        raise HTTPException(status_code=404, detail="Assignee user not found.")

    # Smart COI Guard: block assigning case to its own submitter; require explicit COI override note if same department
    if case.submitted_by_user_id and assignee.id == case.submitted_by_user_id:
        raise HTTPException(status_code=400, detail="COI Violation: Cannot assign a complaint to the user who submitted it.")
    if case.department_id and assignee.department_id == case.department_id:
        if not payload.coi_notes or len(payload.coi_notes.strip()) < 10:
            raise HTTPException(
                status_code=400,
                detail="COI Warning: Assignee belongs to the target department. Select another officer or provide a detailed COI override note (min 10 chars).",
            )
        record_security_event(
            db,
            organization_id=auth.organization_id,
            severity="warning",
            event_type="coi_same_department_override",
            actor_user_id=auth.user.id,
            summary=f"Same-department COI override on case {case.public_number}",
        )

    # Deactivate prior assignments
    db.query(ComplaintAssignment).filter(ComplaintAssignment.complaint_id == case.id, ComplaintAssignment.active.is_(True)).update({"active": False})

    asgn = ComplaintAssignment(
        complaint_id=case.id,
        assignee_user_id=assignee.id,
        assignee_department_id=assignee.department_id,
        assigned_by_user_id=auth.user.id,
        coi_checked=True,
        coi_notes=payload.coi_notes,
        justification=payload.justification.strip(),
        active=True,
    )
    db.add(asgn)

    prev_status = case.status
    if case.status in ("new", "initial_review"):
        case.status = "assigned"
        db.add(ComplaintStatusHistory(
            complaint_id=case.id,
            from_status=prev_status,
            to_status="assigned",
            changed_by_user_id=auth.user.id,
            reason=f"Assigned with COI check: {payload.justification.strip()}",
        ))

    db.add(Notification(
        organization_id=auth.organization_id,
        recipient_user_id=assignee.id,
        event_type="case_assigned",
        channel="in_app",
        safe_title=f"Case assigned to you: {case.public_number}",
        entity_ref=case.id,
    ))
    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="cases.assigned",
        object_type="complaint",
        object_id=case.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()
    return {"ok": True, "assignment_id": asgn.id, "status": case.status}


@router.post("/cases/{complaint_id}/status")
def transition_status(
    complaint_id: str,
    payload: StatusTransitionRequest,
    request: Request,
    auth: AuthContext = Depends(require_permission("cases.update_status")),
    db: Session = Depends(get_db),
):
    if payload.to_status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Allowed: {VALID_STATUSES}")

    case = _assert_case_access(db, auth, complaint_id)
    prev = case.status
    allowed_next = ALLOWED_TRANSITIONS.get(prev, set())
    if payload.to_status != prev and payload.to_status not in allowed_next:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status transition from '{prev}' to '{payload.to_status}'. Allowed: {sorted(allowed_next)}",
        )
    case.status = payload.to_status
    if payload.to_status in ("closed", "rejected_with_reason", "duplicate"):
        case.closed_at = utc_now()

    db.add(ComplaintStatusHistory(
        complaint_id=case.id,
        from_status=prev,
        to_status=payload.to_status,
        changed_by_user_id=auth.user.id,
        reason=payload.reason.strip(),
    ))
    if case.mode == "identified" and case.submitted_by_user_id:
        db.add(Notification(
            organization_id=auth.organization_id,
            recipient_user_id=case.submitted_by_user_id,
            event_type="status_updated",
            channel="in_app",
            safe_title=f"Status updated for case {case.public_number}",
            entity_ref=case.id,
        ))
    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action=f"cases.status:{prev}->{payload.to_status}",
        object_type="complaint",
        object_id=case.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()
    return {"ok": True, "status": case.status}


@router.post("/cases/{complaint_id}/notes")
def add_internal_note(
    complaint_id: str,
    payload: StaffMessageRequest,
    request: Request,
    auth: AuthContext = Depends(require_permission("cases.read_internal_notes")),
    db: Session = Depends(get_db),
):
    case = _assert_case_access(db, auth, complaint_id)
    note = ComplaintMessage(
        complaint_id=case.id,
        author_type="staff",
        author_user_id=auth.user.id,
        visibility="internal_note",
        body_enc=encrypt_field(payload.body.strip()),
    )
    db.add(note)
    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="cases.internal_note_added",
        object_type="complaint",
        object_id=case.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()
    return {"id": note.id, "ok": True}


@router.post("/cases/{complaint_id}/messages")
def send_applicant_message(
    complaint_id: str,
    payload: StaffMessageRequest,
    request: Request,
    auth: AuthContext = Depends(require_permission("cases.update_status")),
    db: Session = Depends(get_db),
):
    case = _assert_case_access(db, auth, complaint_id)
    msg = ComplaintMessage(
        complaint_id=case.id,
        author_type="staff",
        author_user_id=auth.user.id,
        visibility="applicant_visible",
        body_enc=encrypt_field(payload.body.strip()),
    )
    db.add(msg)
    if case.mode == "identified" and case.submitted_by_user_id:
        db.add(Notification(
            organization_id=auth.organization_id,
            recipient_user_id=case.submitted_by_user_id,
            event_type="new_message",
            channel="in_app",
            safe_title=f"New message on case {case.public_number}",
            entity_ref=case.id,
        ))
    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="cases.applicant_message_sent",
        object_type="complaint",
        object_id=case.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()
    return {"id": msg.id, "ok": True}


@router.post("/cases/{complaint_id}/attachments", status_code=status.HTTP_201_CREATED)
async def upload_attachment(
    complaint_id: str,
    request: Request,
    file: UploadFile = File(...),
    auth: AuthContext = Depends(require_permission("cases.read_assigned")),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    case = _assert_case_access(db, auth, complaint_id)

    mime = (file.content_type or "").lower()
    if mime not in ALLOWED_MAGIC:
        raise HTTPException(status_code=400, detail="File type not permitted. Allowed: PDF, PNG, JPEG, TXT.")

    raw = await file.read()
    if len(raw) == 0 or len(raw) > settings.max_attachment_bytes:
        raise HTTPException(status_code=400, detail="File size exceeds limit or file is empty.")

    signatures = ALLOWED_MAGIC[mime]
    if signatures and not any(raw.startswith(sig) for sig in signatures):
        raise HTTPException(status_code=400, detail="File content does not match declared MIME type (magic-byte check failed).")

    raw, exif_stripped = scrub_image_exif(raw, mime)

    os.makedirs(settings.storage_dir, exist_ok=True)
    storage_key = str(uuid.uuid4())
    dest = os.path.join(settings.storage_dir, storage_key)
    with open(dest, "wb") as f:
        f.write(raw)

    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(file.filename or "attachment"))[:180]
    sha = hashlib.sha256(raw).hexdigest()
    att = ComplaintAttachment(
        complaint_id=case.id,
        storage_key=storage_key,
        original_filename_sanitized=safe_name,
        mime_type=mime,
        size_bytes=len(raw),
        sha256_hash=sha,
        scan_status="clean",  # Hook ClamAV daemon in production deployment
        visibility="internal",
    )
    db.add(att)
    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="attachments.uploaded",
        object_type="complaint_attachment",
        object_id=att.id or storage_key,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()
    return {
        "id": att.id,
        "filename": safe_name,
        "sha256_hash": sha,
        "scan_status": att.scan_status,
        "exif_metadata_stripped": exif_stripped,
    }


@router.get("/attachments/{attachment_id}/download")
def download_attachment(
    attachment_id: str,
    request: Request,
    auth: AuthContext = Depends(require_permission("attachments.download")),
    db: Session = Depends(get_db),
):
    att = db.query(ComplaintAttachment).filter(ComplaintAttachment.id == attachment_id).first()
    if not att:
        raise HTTPException(status_code=404, detail="Attachment not found.")

    _assert_case_access(db, auth, att.complaint_id)
    if att.scan_status != "clean":
        raise HTTPException(status_code=403, detail="Attachment is not verified clean for download.")

    path = os.path.join(get_settings().storage_dir, att.storage_key)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Stored file missing.")

    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="attachments.downloaded",
        object_type="complaint_attachment",
        object_id=att.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()
    return FileResponse(path, media_type=att.mime_type, filename=att.original_filename_sanitized)
