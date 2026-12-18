"""Append-only hash-chained Audit Log & Security Event service with concurrency lock."""
import threading
from sqlalchemy.orm import Session

from app.core.security import compute_audit_entry_hash, hash_ip, utc_now
from app.db.models import AuditLog, Organization, SecurityEvent

GENESIS_HASH = "0" * 64
_audit_lock = threading.Lock()


def record_audit(
    db: Session,
    *,
    organization_id: str,
    actor_user_id: str | None,
    actor_role: str,
    action: str,
    object_type: str,
    object_id: str,
    outcome: str = "allow",
    client_ip: str | None = None,
) -> AuditLog:
    with _audit_lock:
        # Row-level lock on Organization row in PostgreSQL serializes cross-worker audit chain appends
        bind = db.get_bind()
        if bind is not None and bind.dialect.name != "sqlite":
            db.query(Organization).filter(Organization.id == organization_id).with_for_update().first()

        last = (
            db.query(AuditLog)
            .filter(AuditLog.organization_id == organization_id)
            .order_by(AuditLog.id.desc())
            .first()
        )
        prev_hash = last.entry_hash if last else GENESIS_HASH
        now = utc_now()
        now_iso = now.isoformat()
        entry_hash = compute_audit_entry_hash(
            prev_hash=prev_hash,
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            action=action,
            object_type=object_type,
            object_id=str(object_id),
            outcome=outcome,
            created_at_iso=now_iso,
        )
        row = AuditLog(
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            action=action,
            object_type=object_type,
            object_id=str(object_id),
            outcome=outcome,
            ip_hash=hash_ip(client_ip),
            prev_hash=prev_hash,
            entry_hash=entry_hash,
            created_at=now,
        )
        db.add(row)
        db.flush()
        return row


def record_security_event(
    db: Session,
    *,
    organization_id: str,
    severity: str,
    event_type: str,
    actor_user_id: str | None,
    summary: str,
) -> SecurityEvent:
    ev = SecurityEvent(
        organization_id=organization_id,
        severity=severity,
        event_type=event_type,
        actor_user_id=actor_user_id,
        summary=summary[:255],
    )
    db.add(ev)
    db.flush()
    return ev


def verify_audit_chain(db: Session, organization_id: str) -> dict:
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.organization_id == organization_id)
        .order_by(AuditLog.id.asc())
        .all()
    )
    expected_prev = GENESIS_HASH
    for r in rows:
        created_iso = r.created_at.isoformat() if r.created_at.tzinfo else r.created_at.replace(tzinfo=utc_now().tzinfo).isoformat()
        recomputed = compute_audit_entry_hash(
            prev_hash=r.prev_hash,
            organization_id=r.organization_id,
            actor_user_id=r.actor_user_id,
            actor_role=r.actor_role,
            action=r.action,
            object_type=r.object_type,
            object_id=r.object_id,
            outcome=r.outcome,
            created_at_iso=created_iso,
        )
        if r.prev_hash != expected_prev or recomputed != r.entry_hash:
            return {"intact": False, "checked_entries": len(rows), "broken_entry_id": r.id}
        expected_prev = r.entry_hash
    return {"intact": True, "checked_entries": len(rows), "broken_entry_id": None}
