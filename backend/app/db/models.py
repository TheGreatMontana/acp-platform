"""UACP PostgreSQL-compatible SQLAlchemy 2.x Data Model (all 17+ entities from ТЗ Section 7)."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db.session import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utc() -> datetime:
    return datetime.now(timezone.utc)


class Organization(Base):
    __tablename__ = "organizations"
    id = Column(String(36), primary_key=True, default=_uuid)
    slug = Column(String(64), unique=True, nullable=False, index=True)
    name_uz = Column(String(255), nullable=False)
    name_ru = Column(String(255), nullable=False)
    name_en = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class Department(Base):
    __tablename__ = "departments"
    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    code = Column(String(64), nullable=False)
    name_uz = Column(String(255), nullable=False)
    name_ru = Column(String(255), nullable=False)
    name_en = Column(String(255), nullable=False)
    is_selectable_in_intake = Column(Boolean, default=True, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class Role(Base):
    __tablename__ = "roles"
    id = Column(String(36), primary_key=True, default=_uuid)
    code = Column(String(64), unique=True, nullable=False)
    name_uz = Column(String(128), nullable=False)
    name_ru = Column(String(128), nullable=False)
    name_en = Column(String(128), nullable=False)
    requires_mfa = Column(Boolean, default=False, nullable=False)


class Permission(Base):
    __tablename__ = "permissions"
    id = Column(String(36), primary_key=True, default=_uuid)
    code = Column(String(96), unique=True, nullable=False)
    description = Column(String(255), nullable=False)


class RolePermission(Base):
    __tablename__ = "role_permissions"
    id = Column(String(36), primary_key=True, default=_uuid)
    role_id = Column(String(36), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False)
    permission_id = Column(String(36), ForeignKey("permissions.id", ondelete="CASCADE"), nullable=False)
    __table_args__ = (UniqueConstraint("role_id", "permission_id", name="uq_role_perm"),)


class User(Base):
    __tablename__ = "users"
    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    phone = Column(String(64), nullable=True)
    mfa_enabled = Column(Boolean, default=False, nullable=False)
    mfa_secret_enc = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class UserRole(Base):
    __tablename__ = "user_roles"
    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role_id = Column(String(36), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False)
    department_scope_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    __table_args__ = (UniqueConstraint("user_id", "role_id", name="uq_user_role"),)


class UserSession(Base):
    __tablename__ = "user_sessions"
    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    mfa_verified = Column(Boolean, default=False, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class ComplaintCategory(Base):
    __tablename__ = "complaint_categories"
    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(64), nullable=False)
    name_uz = Column(String(255), nullable=False)
    name_ru = Column(String(255), nullable=False)
    name_en = Column(String(255), nullable=False)
    default_sla_days = Column(Integer, default=15, nullable=False)  # DEV_DEFAULT
    is_active = Column(Boolean, default=True, nullable=False)


VALID_STATUSES = (
    "new",
    "initial_review",
    "assigned",
    "in_progress",
    "awaiting_info",
    "referred_external",
    "decision_made",
    "closed",
    "rejected_with_reason",
    "duplicate",
    "redirected",
    "suspended",
)


class Complaint(Base):
    __tablename__ = "complaints"
    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    public_number = Column(String(32), unique=True, nullable=False, index=True)
    mode = Column(String(24), nullable=False)  # anonymous | identified
    # Strictly NULL for anonymous complaints
    submitted_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    category_id = Column(String(36), ForeignKey("complaint_categories.id", ondelete="RESTRICT"), nullable=False)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    description_enc = Column(Text, nullable=False)
    event_period_text = Column(String(128), nullable=True)
    status = Column(String(32), default="new", nullable=False, index=True)
    due_at = Column(DateTime(timezone=True), nullable=True)
    retention_until = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)
    closed_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint("mode IN ('anonymous', 'identified')", name="ck_complaint_mode"),
        Index("ix_complaints_org_status_created", "organization_id", "status", "created_at"),
    )


class ComplaintIdentityVault(Base):
    """Separated encrypted identity storage ONLY for identified complaints."""
    __tablename__ = "complaint_identity_vault"
    id = Column(String(36), primary_key=True, default=_uuid)
    complaint_id = Column(String(36), ForeignKey("complaints.id", ondelete="CASCADE"), unique=True, nullable=False)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    identity_payload_enc = Column(Text, nullable=False)
    preferred_channel = Column(String(64), default="in_app", nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class AnonymousTrackingCredential(Base):
    """Stores ONLY salted Argon2id hash of one-time anonymous tracking secret."""
    __tablename__ = "anonymous_tracking_credentials"
    id = Column(String(36), primary_key=True, default=_uuid)
    complaint_id = Column(String(36), ForeignKey("complaints.id", ondelete="CASCADE"), unique=True, nullable=False)
    secret_hash = Column(String(255), nullable=False)
    failed_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class ComplaintAttachment(Base):
    __tablename__ = "complaint_attachments"
    id = Column(String(36), primary_key=True, default=_uuid)
    complaint_id = Column(String(36), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True)
    storage_key = Column(String(128), unique=True, nullable=False)
    original_filename_sanitized = Column(String(255), nullable=False)
    mime_type = Column(String(128), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    sha256_hash = Column(String(64), nullable=False)
    scan_status = Column(String(24), default="clean", nullable=False)  # pending | clean | quarantined
    visibility = Column(String(24), default="internal", nullable=False)  # internal | applicant_safe
    uploaded_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class ComplaintStatusHistory(Base):
    __tablename__ = "complaint_status_history"
    id = Column(String(36), primary_key=True, default=_uuid)
    complaint_id = Column(String(36), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True)
    from_status = Column(String(32), nullable=True)
    to_status = Column(String(32), nullable=False)
    changed_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reason = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class ComplaintAssignment(Base):
    __tablename__ = "complaint_assignments"
    id = Column(String(36), primary_key=True, default=_uuid)
    complaint_id = Column(String(36), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True)
    assignee_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    assignee_department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    assigned_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    coi_checked = Column(Boolean, default=False, nullable=False)
    coi_notes = Column(Text, nullable=True)
    justification = Column(Text, nullable=False)
    active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class ComplaintMessage(Base):
    __tablename__ = "complaint_messages"
    id = Column(String(36), primary_key=True, default=_uuid)
    complaint_id = Column(String(36), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True)
    author_type = Column(String(24), nullable=False)  # applicant | staff
    author_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    visibility = Column(String(24), nullable=False)  # internal_note | applicant_visible
    body_enc = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class RiskRegister(Base):
    __tablename__ = "risk_register"
    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    process_name = Column(String(255), nullable=False)
    risk_category = Column(String(128), nullable=False)
    description = Column(Text, nullable=False)
    root_cause = Column(Text, nullable=False)
    potential_impact = Column(Text, nullable=False)
    owner_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(32), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class RiskAssessment(Base):
    """Implements L7 continuous risk bands: Low 1-5, Medium 6-12, High 13-25."""
    __tablename__ = "risk_assessments"
    id = Column(String(36), primary_key=True, default=_uuid)
    risk_id = Column(String(36), ForeignKey("risk_register.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_type = Column(String(24), nullable=False)  # inherent | residual
    probability_score = Column(Integer, nullable=False)
    impact_score = Column(Integer, nullable=False)
    total_score = Column(Integer, nullable=False)
    overall_level = Column(String(16), nullable=False)  # low | medium | high
    methodology_version = Column(String(32), default="DEV_DEFAULT_v1", nullable=False)
    rationale = Column(Text, nullable=False)
    assessed_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    assessed_at = Column(DateTime(timezone=True), default=_utc, nullable=False)
    __table_args__ = (
        CheckConstraint("probability_score BETWEEN 1 AND 5", name="ck_risk_prob"),
        CheckConstraint("impact_score BETWEEN 1 AND 5", name="ck_risk_impact"),
    )


class ActionPlan(Base):
    __tablename__ = "action_plans"
    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    period_label = Column(String(64), nullable=False)
    status = Column(String(32), default="active", nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class PreventiveMeasure(Base):
    __tablename__ = "preventive_measures"
    id = Column(String(36), primary_key=True, default=_uuid)
    action_plan_id = Column(String(36), ForeignKey("action_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    risk_id = Column(String(36), ForeignKey("risk_register.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    owner_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    due_at = Column(DateTime(timezone=True), nullable=False)
    status = Column(String(32), default="planned", nullable=False)  # planned | in_progress | completed | overdue
    comment = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class Notification(Base):
    """Strictly redacted in-app notifications (no complaint text, PII, or secrets)."""
    __tablename__ = "notifications"
    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    recipient_user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(String(64), nullable=False)
    channel = Column(String(24), default="in_app", nullable=False)
    safe_title = Column(String(255), nullable=False)
    entity_ref = Column(String(128), nullable=True)
    read_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class AuditLog(Base):
    """Append-only hash-chained audit trail."""
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    actor_role = Column(String(64), nullable=False)
    action = Column(String(96), nullable=False)
    object_type = Column(String(64), nullable=False)
    object_id = Column(String(64), nullable=False)
    outcome = Column(String(24), nullable=False)  # allow | deny | error
    ip_hash = Column(String(32), nullable=False)
    prev_hash = Column(String(64), nullable=False)
    entry_hash = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class SecurityEvent(Base):
    __tablename__ = "security_events"
    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    severity = Column(String(16), nullable=False)  # info | warning | critical
    event_type = Column(String(64), nullable=False)
    actor_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    summary = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class PublicReport(Base):
    __tablename__ = "public_reports"
    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    period_label = Column(String(64), nullable=False)
    title_uz = Column(String(255), nullable=False)
    title_ru = Column(String(255), nullable=False)
    title_en = Column(String(255), nullable=False)
    summary_json = Column(JSON, nullable=False)
    is_published = Column(Boolean, default=True, nullable=False)
    published_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class PublicContent(Base):
    __tablename__ = "public_content"
    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    content_type = Column(String(32), nullable=False)  # news | normative_doc | faq
    title_uz = Column(String(255), nullable=False)
    title_ru = Column(String(255), nullable=False)
    title_en = Column(String(255), nullable=False)
    body_uz = Column(Text, nullable=False)
    body_ru = Column(Text, nullable=False)
    body_en = Column(Text, nullable=False)
    is_published = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utc, nullable=False)


class SystemSetting(Base):
    __tablename__ = "system_settings"
    id = Column(String(36), primary_key=True, default=_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    key = Column(String(96), nullable=False)
    value_json = Column(JSON, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_utc, nullable=False)
    __table_args__ = (UniqueConstraint("organization_id", "key", name="uq_org_setting"),)
