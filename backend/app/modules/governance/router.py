"""Risk Register, Preventive Action Plans, Aggregated Analytics, System Admin (isolated), and System Auditor."""
import csv
import io
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.security import encrypt_field, generate_totp_secret, hash_password, utc_now
from app.db.models import (
    ActionPlan,
    AuditLog,
    Complaint,
    ComplaintCategory,
    Department,
    PreventiveMeasure,
    PublicReport,
    RiskAssessment,
    RiskRegister,
    Role,
    SecurityEvent,
    SystemSetting,
    User,
    UserRole,
)
from app.db.session import get_db
from app.modules.audit.service import record_audit, record_security_event, verify_audit_chain
from app.modules.auth.deps import AuthContext, require_permission
from app.modules.intelligence.engine import detect_systemic_hotspots

router = APIRouter(prefix="/api/v1", tags=["Risks, Plans, Analytics, Admin & Audit"])


def _risk_level_from_score(score: int) -> str:
    """L7 continuous bands (DEV_DEFAULT): Low 1-5, Medium 6-12, High 13-25."""
    if score <= 5:
        return "low"
    if score <= 12:
        return "medium"
    return "high"


class RiskCreateRequest(BaseModel):
    department_id: str | None = None
    process_name: str = Field(min_length=3, max_length=255)
    risk_category: str = Field(min_length=3, max_length=128)
    description: str = Field(min_length=10, max_length=3000)
    root_cause: str = Field(min_length=5, max_length=2000)
    potential_impact: str = Field(min_length=5, max_length=2000)
    probability_score: int = Field(ge=1, le=5)
    impact_score: int = Field(ge=1, le=5)
    rationale: str = Field(min_length=5, max_length=1000)


class RiskAssessmentRequest(BaseModel):
    assessment_type: str = Field(pattern="^(inherent|residual)$")
    probability_score: int = Field(ge=1, le=5)
    impact_score: int = Field(ge=1, le=5)
    rationale: str = Field(min_length=5, max_length=1000)


class ActionPlanCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    period_label: str = Field(min_length=3, max_length=64)


class MeasureCreateRequest(BaseModel):
    action_plan_id: str
    risk_id: str | None = None
    title: str = Field(min_length=3, max_length=255)
    owner_user_id: str | None = None
    due_at: datetime


class MeasureUpdateRequest(BaseModel):
    status: str = Field(pattern="^(planned|in_progress|completed|overdue)$")
    comment: str | None = None


class AdminUserCreateRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=12, max_length=128)
    department_id: str | None = None
    role_codes: list[str] = Field(min_length=1)


class AdminRolesUpdateRequest(BaseModel):
    role_codes: list[str] = Field(min_length=1)


class AdminCategoryCreateRequest(BaseModel):
    code: str = Field(min_length=2, max_length=64)
    name_uz: str = Field(min_length=2, max_length=255)
    name_ru: str = Field(min_length=2, max_length=255)
    name_en: str = Field(min_length=2, max_length=255)
    default_sla_days: int = Field(default=15, ge=1, le=90)


class AdminDepartmentCreateRequest(BaseModel):
    code: str = Field(min_length=2, max_length=64)
    parent_id: str | None = None
    name_uz: str = Field(min_length=2, max_length=255)
    name_ru: str = Field(min_length=2, max_length=255)
    name_en: str = Field(min_length=2, max_length=255)


class SettingUpdateRequest(BaseModel):
    value_json: dict


# ==================== RISK REGISTER ====================
@router.get("/risks")
def list_risks(auth: AuthContext = Depends(require_permission("risks.read")), db: Session = Depends(get_db)):
    risks = db.query(RiskRegister).filter(RiskRegister.organization_id == auth.organization_id).order_by(RiskRegister.created_at.desc()).all()
    out = []
    for r in risks:
        assessments = db.query(RiskAssessment).filter(RiskAssessment.risk_id == r.id).order_by(RiskAssessment.assessed_at.desc()).all()
        latest = assessments[0] if assessments else None
        out.append({
            "id": r.id,
            "department_id": r.department_id,
            "process_name": r.process_name,
            "risk_category": r.risk_category,
            "description": r.description,
            "root_cause": r.root_cause,
            "potential_impact": r.potential_impact,
            "status": r.status,
            "latest_assessment": {
                "assessment_type": latest.assessment_type,
                "probability_score": latest.probability_score,
                "impact_score": latest.impact_score,
                "total_score": latest.total_score,
                "overall_level": latest.overall_level,
                "methodology_version": latest.methodology_version,
                "rationale": latest.rationale,
                "assessed_at": latest.assessed_at.isoformat(),
            } if latest else None,
            "history_count": len(assessments),
        })
    return out


@router.post("/risks", status_code=status.HTTP_201_CREATED)
def create_risk(
    payload: RiskCreateRequest,
    request: Request,
    auth: AuthContext = Depends(require_permission("risks.manage")),
    db: Session = Depends(get_db),
):
    risk = RiskRegister(
        organization_id=auth.organization_id,
        department_id=payload.department_id,
        process_name=payload.process_name.strip(),
        risk_category=payload.risk_category.strip(),
        description=payload.description.strip(),
        root_cause=payload.root_cause.strip(),
        potential_impact=payload.potential_impact.strip(),
        owner_user_id=auth.user.id,
    )
    db.add(risk)
    db.flush()

    total = payload.probability_score * payload.impact_score
    level = _risk_level_from_score(total)
    db.add(RiskAssessment(
        risk_id=risk.id,
        assessment_type="inherent",
        probability_score=payload.probability_score,
        impact_score=payload.impact_score,
        total_score=total,
        overall_level=level,
        methodology_version="DEV_DEFAULT_v1",
        rationale=payload.rationale.strip(),
        assessed_by_user_id=auth.user.id,
    ))
    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="risks.created",
        object_type="risk_register",
        object_id=risk.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()
    return {"id": risk.id, "total_score": total, "overall_level": level}


@router.post("/risks/{risk_id}/assessments", status_code=status.HTTP_201_CREATED)
def assess_risk(
    risk_id: str,
    payload: RiskAssessmentRequest,
    request: Request,
    auth: AuthContext = Depends(require_permission("risks.manage")),
    db: Session = Depends(get_db),
):
    risk = db.query(RiskRegister).filter(RiskRegister.id == risk_id, RiskRegister.organization_id == auth.organization_id).first()
    if not risk:
        raise HTTPException(status_code=404, detail="Risk not found.")

    total = payload.probability_score * payload.impact_score
    level = _risk_level_from_score(total)
    a = RiskAssessment(
        risk_id=risk.id,
        assessment_type=payload.assessment_type,
        probability_score=payload.probability_score,
        impact_score=payload.impact_score,
        total_score=total,
        overall_level=level,
        methodology_version="DEV_DEFAULT_v1",
        rationale=payload.rationale.strip(),
        assessed_by_user_id=auth.user.id,
    )
    db.add(a)
    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action=f"risks.assessed:{payload.assessment_type}",
        object_type="risk_register",
        object_id=risk.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()
    return {"id": a.id, "total_score": total, "overall_level": level}


# ==================== ACTION PLANS ====================
@router.get("/action-plans")
def list_action_plans(auth: AuthContext = Depends(require_permission("action_plans.read")), db: Session = Depends(get_db)):
    plans = db.query(ActionPlan).filter(ActionPlan.organization_id == auth.organization_id).order_by(ActionPlan.created_at.desc()).all()
    out = []
    for p in plans:
        measures = db.query(PreventiveMeasure).filter(PreventiveMeasure.action_plan_id == p.id).order_by(PreventiveMeasure.due_at.asc()).all()
        out.append({
            "id": p.id,
            "title": p.title,
            "period_label": p.period_label,
            "status": p.status,
            "measures": [
                {
                    "id": m.id,
                    "title": m.title,
                    "risk_id": m.risk_id,
                    "owner_user_id": m.owner_user_id,
                    "due_at": m.due_at.isoformat(),
                    "status": m.status,
                    "comment": m.comment,
                }
                for m in measures
            ],
        })
    return out


@router.post("/action-plans", status_code=status.HTTP_201_CREATED)
def create_action_plan(
    payload: ActionPlanCreateRequest,
    auth: AuthContext = Depends(require_permission("action_plans.manage")),
    db: Session = Depends(get_db),
):
    p = ActionPlan(organization_id=auth.organization_id, title=payload.title.strip(), period_label=payload.period_label.strip())
    db.add(p)
    db.commit()
    return {"id": p.id, "title": p.title}


@router.post("/action-plans/measures", status_code=status.HTTP_201_CREATED)
def create_measure(
    payload: MeasureCreateRequest,
    auth: AuthContext = Depends(require_permission("action_plans.manage")),
    db: Session = Depends(get_db),
):
    plan = db.query(ActionPlan).filter(ActionPlan.id == payload.action_plan_id, ActionPlan.organization_id == auth.organization_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Action plan not found.")
    m = PreventiveMeasure(
        action_plan_id=plan.id,
        risk_id=payload.risk_id,
        title=payload.title.strip(),
        owner_user_id=payload.owner_user_id or auth.user.id,
        due_at=payload.due_at,
    )
    db.add(m)
    db.commit()
    return {"id": m.id, "status": m.status}


@router.patch("/action-plans/measures/{measure_id}")
def update_measure(
    measure_id: str,
    payload: MeasureUpdateRequest,
    request: Request,
    auth: AuthContext = Depends(require_permission("action_plans.manage")),
    db: Session = Depends(get_db),
):
    m = (
        db.query(PreventiveMeasure)
        .join(ActionPlan, ActionPlan.id == PreventiveMeasure.action_plan_id)
        .filter(
            PreventiveMeasure.id == measure_id,
            ActionPlan.organization_id == auth.organization_id,
        )
        .first()
    )
    if not m:
        raise HTTPException(status_code=404, detail="Measure not found.")
    m.status = payload.status
    if payload.comment is not None:
        m.comment = payload.comment.strip()
    m.updated_at = utc_now()
    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action=f"action_plans.measure_status:{payload.status}",
        object_type="preventive_measure",
        object_id=m.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()
    return {"ok": True, "status": m.status}


# ==================== MANAGEMENT ANALYTICS ====================
@router.get("/analytics/overview")
def analytics_overview(auth: AuthContext = Depends(require_permission("analytics.read_aggregated")), db: Session = Depends(get_db)):
    now = utc_now()
    complaints = db.query(Complaint).filter(Complaint.organization_id == auth.organization_id).all()
    cats = {c.id: c for c in db.query(ComplaintCategory).filter(ComplaintCategory.organization_id == auth.organization_id).all()}

    total = len(complaints)
    closed = [c for c in complaints if c.status in ("closed", "rejected_with_reason", "duplicate")]
    open_cases = [c for c in complaints if c not in closed]

    overdue = 0
    for c in open_cases:
        if c.due_at:
            due = c.due_at if c.due_at.tzinfo else c.due_at.replace(tzinfo=timezone.utc)
            if due < now:
                overdue += 1

    durations = []
    for c in closed:
        if c.closed_at and c.created_at:
            ca = c.created_at if c.created_at.tzinfo else c.created_at.replace(tzinfo=timezone.utc)
            cl = c.closed_at if c.closed_at.tzinfo else c.closed_at.replace(tzinfo=timezone.utc)
            durations.append((cl - ca).total_seconds() / 86400.0)
    mean_days = round(sum(durations) / len(durations), 1) if durations else 0.0

    by_status: dict[str, int] = {}
    by_category: dict[str, int] = {}
    for c in complaints:
        by_status[c.status] = by_status.get(c.status, 0) + 1
        cname = cats[c.category_id].name_uz if c.category_id in cats else c.category_id
        by_category[cname] = by_category.get(cname, 0) + 1

    risks = db.query(RiskRegister).filter(RiskRegister.organization_id == auth.organization_id).all()
    high_risks = 0
    for r in risks:
        latest = db.query(RiskAssessment).filter(RiskAssessment.risk_id == r.id).order_by(RiskAssessment.assessed_at.desc()).first()
        if latest and latest.overall_level == "high":
            high_risks += 1

    measures = (
        db.query(PreventiveMeasure)
        .join(ActionPlan, ActionPlan.id == PreventiveMeasure.action_plan_id)
        .filter(ActionPlan.organization_id == auth.organization_id)
        .all()
    )
    completed_measures = sum(1 for m in measures if m.status == "completed")

    return {
        "total_complaints": total,
        "open_complaints": len(open_cases),
        "closed_complaints": len(closed),
        "overdue_complaints": overdue,
        "overdue_pct": round((overdue / len(open_cases)) * 100, 1) if open_cases else 0.0,
        "mean_processing_days": mean_days,
        "by_status": by_status,
        "by_category": by_category,
        "risk_summary": {"total_risks": len(risks), "high_risks": high_risks},
        "action_plan_summary": {
            "total_measures": len(measures),
            "completed_measures": completed_measures,
            "completion_pct": round((completed_measures / len(measures)) * 100, 1) if measures else 0.0,
        },
        "systemic_hotspots": detect_systemic_hotspots(db, auth.organization_id),
    }


# ==================== SYSTEM ADMIN (ISOLATED FROM CASE CONTENTS) ====================
@router.get("/admin/users")
def admin_list_users(auth: AuthContext = Depends(require_permission("system.manage_users_roles")), db: Session = Depends(get_db)):
    users = db.query(User).filter(User.organization_id == auth.organization_id).order_by(User.created_at.desc()).all()
    roles_all = {r.id: r.code for r in db.query(Role).all()}
    out = []
    for u in users:
        rcodes = [roles_all[ur.role_id] for ur in db.query(UserRole).filter(UserRole.user_id == u.id).all() if ur.role_id in roles_all]
        out.append({
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "department_id": u.department_id,
            "roles": sorted(rcodes),
            "mfa_enabled": u.mfa_enabled,
            "is_active": u.is_active,
        })
    return out


@router.post("/admin/users", status_code=status.HTTP_201_CREATED)
def admin_create_user(
    payload: AdminUserCreateRequest,
    request: Request,
    auth: AuthContext = Depends(require_permission("system.manage_users_roles")),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already registered.")

    roles = db.query(Role).filter(Role.code.in_(payload.role_codes)).all()
    if len(roles) != len(set(payload.role_codes)):
        raise HTTPException(status_code=400, detail="One or more invalid role codes.")

    needs_mfa = any(r.requires_mfa for r in roles)
    totp_secret = generate_totp_secret() if needs_mfa else None
    u = User(
        organization_id=auth.organization_id,
        department_id=payload.department_id,
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        mfa_enabled=needs_mfa,
        mfa_secret_enc=encrypt_field(totp_secret) if totp_secret else None,
    )
    db.add(u)
    db.flush()
    for r in roles:
        db.add(UserRole(user_id=u.id, role_id=r.id))

    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="admin.user_created",
        object_type="user",
        object_id=u.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    record_security_event(
        db,
        organization_id=auth.organization_id,
        severity="info",
        event_type="user_provisioned",
        actor_user_id=auth.user.id,
        summary=f"Provisioned user {u.id} with roles {sorted(payload.role_codes)}",
    )
    db.commit()
    resp_out: dict = {"id": u.id, "email": u.email, "roles": sorted(payload.role_codes), "mfa_enabled": needs_mfa}
    if totp_secret:
        import pyotp
        resp_out["mfa_enrollment_secret_once"] = totp_secret
        resp_out["mfa_otpauth_uri_once"] = pyotp.TOTP(totp_secret).provisioning_uri(name=u.email, issuer_name="UACP BuxDU")
    return resp_out


@router.put("/admin/users/{user_id}/roles")
def admin_update_user_roles(
    user_id: str,
    payload: AdminRolesUpdateRequest,
    request: Request,
    auth: AuthContext = Depends(require_permission("system.manage_users_roles")),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id, User.organization_id == auth.organization_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")

    roles = db.query(Role).filter(Role.code.in_(payload.role_codes)).all()
    if len(roles) != len(set(payload.role_codes)):
        raise HTTPException(status_code=400, detail="Invalid role code.")

    db.query(UserRole).filter(UserRole.user_id == target.id).delete()
    for r in roles:
        db.add(UserRole(user_id=target.id, role_id=r.id))

    needs_mfa = any(r.requires_mfa for r in roles)
    newly_provisioned_secret = None
    if needs_mfa:
        target.mfa_enabled = True
        if not target.mfa_secret_enc:
            newly_provisioned_secret = generate_totp_secret()
            target.mfa_secret_enc = encrypt_field(newly_provisioned_secret)

    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="admin.roles_updated",
        object_type="user",
        object_id=target.id,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    record_security_event(
        db,
        organization_id=auth.organization_id,
        severity="critical",
        event_type="role_assignment_changed",
        actor_user_id=auth.user.id,
        summary=f"Changed roles for user {target.id} to {sorted(payload.role_codes)}",
    )
    db.commit()
    out: dict = {"ok": True, "roles": sorted(payload.role_codes), "mfa_enabled": target.mfa_enabled}
    if newly_provisioned_secret:
        import pyotp
        out["mfa_enrollment_secret_once"] = newly_provisioned_secret
        out["mfa_otpauth_uri_once"] = pyotp.TOTP(newly_provisioned_secret).provisioning_uri(name=target.email, issuer_name="UACP BuxDU")
    return out


@router.get("/admin/departments")
def admin_list_departments(auth: AuthContext = Depends(require_permission("system.manage_dictionaries")), db: Session = Depends(get_db)):
    rows = db.query(Department).filter(Department.organization_id == auth.organization_id).all()
    return [{"id": d.id, "code": d.code, "parent_id": d.parent_id, "name_uz": d.name_uz, "name_ru": d.name_ru, "name_en": d.name_en, "is_active": d.is_active} for d in rows]


@router.post("/admin/departments", status_code=status.HTTP_201_CREATED)
def admin_create_department(payload: AdminDepartmentCreateRequest, auth: AuthContext = Depends(require_permission("system.manage_dictionaries")), db: Session = Depends(get_db)):
    d = Department(organization_id=auth.organization_id, **payload.model_dump())
    db.add(d)
    db.commit()
    return {"id": d.id, "code": d.code}


@router.get("/admin/categories")
def admin_list_categories(auth: AuthContext = Depends(require_permission("system.manage_dictionaries")), db: Session = Depends(get_db)):
    rows = db.query(ComplaintCategory).filter(ComplaintCategory.organization_id == auth.organization_id).all()
    return [{"id": c.id, "code": c.code, "name_uz": c.name_uz, "name_ru": c.name_ru, "name_en": c.name_en, "default_sla_days": c.default_sla_days, "is_active": c.is_active} for c in rows]


@router.post("/admin/categories", status_code=status.HTTP_201_CREATED)
def admin_create_category(payload: AdminCategoryCreateRequest, auth: AuthContext = Depends(require_permission("system.manage_dictionaries")), db: Session = Depends(get_db)):
    c = ComplaintCategory(organization_id=auth.organization_id, **payload.model_dump())
    db.add(c)
    db.commit()
    return {"id": c.id, "code": c.code}


@router.get("/admin/settings")
def admin_get_settings(auth: AuthContext = Depends(require_permission("system.manage_dictionaries")), db: Session = Depends(get_db)):
    rows = db.query(SystemSetting).filter(SystemSetting.organization_id == auth.organization_id).all()
    return {r.key: r.value_json for r in rows}


@router.patch("/admin/settings/{key}")
def admin_update_setting(
    key: str,
    payload: SettingUpdateRequest,
    request: Request,
    auth: AuthContext = Depends(require_permission("system.manage_dictionaries")),
    db: Session = Depends(get_db),
):
    row = db.query(SystemSetting).filter(SystemSetting.organization_id == auth.organization_id, SystemSetting.key == key).first()
    if row:
        row.value_json = payload.value_json
        row.updated_at = utc_now()
    else:
        row = SystemSetting(organization_id=auth.organization_id, key=key, value_json=payload.value_json)
        db.add(row)
    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action=f"admin.setting_updated:{key}",
        object_type="system_setting",
        object_id=key,
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()
    return {"ok": True, "key": key}


# ==================== SYSTEM AUDITOR ====================
@router.get("/audit/logs")
def auditor_logs(auth: AuthContext = Depends(require_permission("audit.read_and_export")), db: Session = Depends(get_db)):
    rows = db.query(AuditLog).filter(AuditLog.organization_id == auth.organization_id).order_by(AuditLog.id.desc()).limit(200).all()
    return [
        {
            "id": r.id,
            "actor_user_id": r.actor_user_id,
            "actor_role": r.actor_role,
            "action": r.action,
            "object_type": r.object_type,
            "object_id": r.object_id,
            "outcome": r.outcome,
            "ip_hash": r.ip_hash,
            "entry_hash": r.entry_hash[:16],
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/audit/security-events")
def auditor_security_events(auth: AuthContext = Depends(require_permission("audit.read_and_export")), db: Session = Depends(get_db)):
    rows = db.query(SecurityEvent).filter(SecurityEvent.organization_id == auth.organization_id).order_by(SecurityEvent.created_at.desc()).limit(100).all()
    return [
        {
            "id": r.id,
            "severity": r.severity,
            "event_type": r.event_type,
            "actor_user_id": r.actor_user_id,
            "summary": r.summary,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/audit/verify-chain")
def auditor_verify_chain(auth: AuthContext = Depends(require_permission("audit.read_and_export")), db: Session = Depends(get_db)):
    return verify_audit_chain(db, auth.organization_id)


@router.get("/audit/export")
def auditor_export_csv(
    request: Request,
    auth: AuthContext = Depends(require_permission("audit.read_and_export")),
    db: Session = Depends(get_db),
):
    record_audit(
        db,
        organization_id=auth.organization_id,
        actor_user_id=auth.user.id,
        actor_role=",".join(sorted(auth.roles)),
        action="audit.exported_csv",
        object_type="audit_logs",
        object_id="all",
        outcome="allow",
        client_ip=request.client.host if request.client else None,
    )
    db.commit()

    rows = db.query(AuditLog).filter(AuditLog.organization_id == auth.organization_id).order_by(AuditLog.id.desc()).all()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "created_at_utc", "actor_role", "action", "object_type", "object_id", "outcome", "entry_hash"])
    for r in rows:
        w.writerow([r.id, r.created_at.isoformat(), r.actor_role, r.action, r.object_type, r.object_id, r.outcome, r.entry_hash])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue().encode("utf-8-sig")]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=uacp_audit_logs.csv"},
    )
