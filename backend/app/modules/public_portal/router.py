"""Public Portal API — Multi-Tenant (BuxDU, Bukhara Region, Republic of Uzbekistan) metadata, news/FAQ, network overview, and k-anonymized stats."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import (
    ActionPlan,
    Complaint,
    ComplaintCategory,
    Department,
    Organization,
    PublicContent,
    PublicReport,
    RiskRegister,
    SystemSetting,
)
from app.db.session import get_db

router = APIRouter(prefix="/api/v1/public", tags=["Public Portal"])

ORG_TIER_MAP = {
    "buxdu": "university",
    "buxoro-viloyati": "regional",
    "uz-respublika": "republic",
}


def _resolve_org(db: Session, org_slug: str | None = None) -> Organization:
    if org_slug:
        found = (
            db.query(Organization)
            .filter(Organization.slug == org_slug.strip().lower(), Organization.is_active.is_(True))
            .first()
        )
        if not found:
            raise HTTPException(status_code=404, detail="Organization contour not found.")
        return found
    default_org = db.query(Organization).filter(Organization.slug == "buxdu", Organization.is_active.is_(True)).first()
    if default_org:
        return default_org
    return db.query(Organization).filter(Organization.is_active.is_(True)).first()


def _list_active_orgs(db: Session) -> list[dict]:
    order = {"buxdu": 0, "buxoro-viloyati": 1, "uz-respublika": 2}
    rows = db.query(Organization).filter(Organization.is_active.is_(True)).all()
    rows.sort(key=lambda o: order.get(o.slug, 99))
    return [
        {
            "id": o.id,
            "slug": o.slug,
            "tier": ORG_TIER_MAP.get(o.slug, "institution"),
            "name_uz": o.name_uz,
            "name_ru": o.name_ru,
            "name_en": o.name_en,
        }
        for o in rows
    ]


@router.get("/portal-meta")
def portal_meta(org_slug: str | None = None, db: Session = Depends(get_db)):
    settings = get_settings()
    org = _resolve_org(db, org_slug)
    cats = (
        db.query(ComplaintCategory)
        .filter(ComplaintCategory.organization_id == org.id, ComplaintCategory.is_active.is_(True))
        .all()
    )
    depts = (
        db.query(Department)
        .filter(
            Department.organization_id == org.id,
            Department.is_active.is_(True),
            Department.is_selectable_in_intake.is_(True),
        )
        .all()
    )
    legal_setting = (
        db.query(SystemSetting)
        .filter(SystemSetting.organization_id == org.id, SystemSetting.key == "legal_notice_draft")
        .first()
    )
    return {
        "environment": settings.environment,
        "organization": {
            "id": org.id,
            "slug": org.slug,
            "tier": ORG_TIER_MAP.get(org.slug, "institution"),
            "name_uz": org.name_uz,
            "name_ru": org.name_ru,
            "name_en": org.name_en,
        },
        "organizations": _list_active_orgs(db),
        "supported_locales": ["uz", "ru", "en"],
        "modes": {
            "anonymous": True,
            "identified": True,
            "confidential": settings.feature_confidential_mode,
        },
        "legal_notice": legal_setting.value_json if legal_setting else {"approved": False},
        "categories": [
            {"id": c.id, "code": c.code, "name_uz": c.name_uz, "name_ru": c.name_ru, "name_en": c.name_en}
            for c in cats
        ],
        "departments": [
            {"id": d.id, "code": d.code, "name_uz": d.name_uz, "name_ru": d.name_ru, "name_en": d.name_en}
            for d in depts
        ],
    }


@router.get("/network-overview")
def network_overview(db: Session = Depends(get_db)):
    """Multi-tenant federation overview across BuxDU, Bukhara Region, and the Republic of Uzbekistan."""
    settings = get_settings()
    k = settings.public_stats_min_k
    orgs = _list_active_orgs(db)
    contours = []
    for o in orgs:
        oid = o["id"]
        dept_cnt = db.query(Department).filter(Department.organization_id == oid, Department.is_active.is_(True)).count()
        risk_cnt = db.query(RiskRegister).filter(RiskRegister.organization_id == oid, RiskRegister.status == "active").count()
        plan_cnt = db.query(ActionPlan).filter(ActionPlan.organization_id == oid).count()
        case_cnt = db.query(Complaint).filter(Complaint.organization_id == oid).count()
        contours.append({
            **o,
            "departments_count": dept_cnt,
            "active_risks_count": risk_cnt,
            "action_plans_count": plan_cnt,
            "complaints_count": case_cnt if case_cnt >= k else None,
            "complaints_suppressed": case_cnt < k,
        })

    return {
        "tenant_isolation_enforced": True,
        "privacy_threshold_k": k,
        "republic_regions_supported": 14,
        "target_universities_uz": 210,
        "contours": contours,
    }


@router.get("/content")
def public_content(content_type: str | None = None, org_slug: str | None = None, db: Session = Depends(get_db)):
    org = _resolve_org(db, org_slug)
    q = db.query(PublicContent).filter(PublicContent.organization_id == org.id, PublicContent.is_published.is_(True))
    if content_type:
        q = q.filter(PublicContent.content_type == content_type)
    rows = q.order_by(PublicContent.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "content_type": r.content_type,
            "title_uz": r.title_uz,
            "title_ru": r.title_ru,
            "title_en": r.title_en,
            "body_uz": r.body_uz,
            "body_ru": r.body_ru,
            "body_en": r.body_en,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/stats")
def public_stats(org_slug: str | None = None, db: Session = Depends(get_db)):
    """Aggregated organization-wide stats ONLY; enforces k-anonymity suppression (k=5 DEV_DEFAULT)."""
    settings = get_settings()
    org = _resolve_org(db, org_slug)
    k = settings.public_stats_min_k

    rows = db.query(Complaint).filter(Complaint.organization_id == org.id).all()
    cats = {c.id: c for c in db.query(ComplaintCategory).filter(ComplaintCategory.organization_id == org.id).all()}

    total = len(rows)
    by_status_raw: dict[str, int] = {}
    by_cat_raw: dict[str, int] = {}
    for r in rows:
        by_status_raw[r.status] = by_status_raw.get(r.status, 0) + 1
        by_cat_raw[r.category_id] = by_cat_raw.get(r.category_id, 0) + 1

    by_status = [
        {"status": st, "count": cnt if cnt >= k else None, "suppressed": cnt < k}
        for st, cnt in by_status_raw.items()
    ]
    by_category = [
        {
            "category_id": cid,
            "name_uz": cats[cid].name_uz if cid in cats else cid,
            "name_ru": cats[cid].name_ru if cid in cats else cid,
            "name_en": cats[cid].name_en if cid in cats else cid,
            "count": cnt if cnt >= k else None,
            "suppressed": cnt < k,
        }
        for cid, cnt in by_cat_raw.items()
    ]

    return {
        "organization_slug": org.slug,
        "total_complaints": total if total >= k else None,
        "total_suppressed": total < k,
        "privacy_threshold_k": k,
        "threshold_tag": "DEV_DEFAULT",
        "department_breakdown_published": False,
        "by_status": by_status,
        "by_category": by_category,
    }


@router.get("/reports")
def public_reports(org_slug: str | None = None, db: Session = Depends(get_db)):
    org = _resolve_org(db, org_slug)
    rows = (
        db.query(PublicReport)
        .filter(PublicReport.organization_id == org.id, PublicReport.is_published.is_(True))
        .order_by(PublicReport.published_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "period_label": r.period_label,
            "title_uz": r.title_uz,
            "title_ru": r.title_ru,
            "title_en": r.title_en,
            "summary": r.summary_json,
            "published_at": r.published_at.isoformat(),
        }
        for r in rows
    ]
