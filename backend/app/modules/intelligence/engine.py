"""
UACP Smart Governance & Triage Intelligence Engine.
NON-NEGOTIABLE COMPLIANCE (ТЗ Section 1.2 & Decision Q2):
- Strictly ADVISORY (`advisory_only = True`) — assists human officers with triage, completeness,
  similarity/duplicate detection, and systemic process risk correlation.
- NEVER determines guilt, NEVER scores individual employees, and NEVER makes binding decisions.
"""
import io
import math
import re
from collections import Counter
from datetime import timedelta, timezone

from PIL import Image
from sqlalchemy.orm import Session

from app.core.security import utc_now
from app.db.models import Complaint, ComplaintCategory, Department, RiskRegister

URGENCY_CRITICAL_STEMS = (
    "tahdid", "qo'rqit", "qorqit", "shantaj", "hayda", "chetlat", "ta'qib", "bosim",
    "таҳдид", "қўрқит", "шантаж", "угрож", "отчисл", "преслед", "давлен",
    "threat", "retaliat", "blackmail", "expel", "extort", "ertaga imtihon", "bugun", "срочно",
)

URGENCY_ELEVATED_STEMS = (
    "pora", "pul so'ra", "pul talab", "dollar", "karta", "пора", "пул сўра", "взятк", "вымог", "bribe",
)

CATEGORY_STEMS: dict[str, tuple[str, ...]] = {
    "bribery_extortion": (
        "pora", "pul", "dollar", "so'm", "som", "karta", "haq", "sotib", "взятк", "деньг", "вымог", "оплат", "пора", "пул", "bribe", "money", "payment",
    ),
    "pressure_retaliation": (
        "bosim", "tahdid", "qo'rqit", "qorqit", "shantaj", "ta'qib", "hayda", "chetlat", "давлен", "угрож", "шантаж", "отчисл", "преслед", "босим", "таҳдид", "threat", "pressure", "retaliat",
    ),
    "unfair_assessment_coi": (
        "adolatsiz", "baho", "ball", "tanish", "qarindosh", "jiyan", "manfaat", "imtihon", "apellyatsiya", "несправедлив", "оценк", "знакомств", "конфликт", "баҳо", "адолатсиз", "unfair", "grade", "conflict",
    ),
    "unauthorized_collections": (
        "yig'im", "yigim", "obuna", "fond", "remont", "ta'mir", "kitob", "majburiy", "сбор", "подписк", "ремонт", "принудительн", "йиғим", "обуна", "collection", "mandatory",
    ),
}

AMOUNT_OR_DATE_RE = re.compile(
    r"(\b\d{2,}\s*(ming|mln|so'm|som|сум|тыс|долл|\$|usd|ball|балл|%)\b|\b202\d\b|\b\d{1,2}[./-]\d{1,2}\b)",
    re.IGNORECASE,
)


def _norm(text: str) -> str:
    return (text or "").lower().replace("‘", "'").replace("’", "'").replace("`", "'").strip()


def analyze_complaint_advisory(
    *,
    description: str,
    current_category_code: str,
    has_department: bool,
    has_period: bool,
    attachment_count: int,
) -> dict:
    clean = _norm(description)
    words = clean.split()
    has_specifics = bool(AMOUNT_OR_DATE_RE.search(clean)) or len(words) >= 18

    # Completeness / Actionability Score (0 - 100)
    score = 25 if len(clean) >= 25 else 10
    if len(words) >= 15:
        score += 20
    if has_department:
        score += 20
    if has_period or bool(re.search(r"\b(202\d|dekabr|noyabr|yanvar|kecha|bugun|сессия|декабр|вчера)\b", clean)):
        score += 15
    if has_specifics:
        score += 10
    if attachment_count > 0:
        score += 10
    score = min(100, score)

    missing_elements: list[str] = []
    if not has_department:
        missing_elements.append("department")
    if not has_period:
        missing_elements.append("event_period")
    if attachment_count == 0:
        missing_elements.append("attachment")
    if len(words) < 12:
        missing_elements.append("detailed_context")

    # Urgency signal
    urgency = "standard"
    urgency_reasons: list[str] = []
    if any(st in clean for st in URGENCY_CRITICAL_STEMS):
        urgency = "critical"
        urgency_reasons.append("threat_or_imminent_pressure_signal")
    elif any(st in clean for st in URGENCY_ELEVATED_STEMS):
        urgency = "elevated"
        urgency_reasons.append("direct_financial_demand_signal")

    # Suggested category alignment
    cat_hits: dict[str, int] = {}
    for code, stems in CATEGORY_STEMS.items():
        hits = sum(1 for st in stems if st in clean)
        if hits > 0:
            cat_hits[code] = hits
    suggested_cat = max(cat_hits, key=cat_hits.get) if cat_hits else None
    category_mismatch = bool(
        suggested_cat
        and suggested_cat != current_category_code
        and (current_category_code == "other" or cat_hits.get(suggested_cat, 0) > cat_hits.get(current_category_code, 0) + 1)
    )

    return {
        "advisory_only": True,
        "completeness_score": score,
        "missing_elements": missing_elements,
        "urgency_signal": urgency,
        "urgency_reasons": urgency_reasons,
        "suggested_category_code": suggested_cat if category_mismatch else None,
    }


def _char_ngrams(text: str, n: int = 3) -> Counter:
    clean = re.sub(r"\s+", " ", _norm(text))
    if len(clean) < n:
        return Counter([clean]) if clean else Counter()
    return Counter(clean[i : i + n] for i in range(len(clean) - n + 1))


def _cosine_similarity(c1: Counter, c2: Counter) -> float:
    if not c1 or not c2:
        return 0.0
    common = set(c1.keys()) & set(c2.keys())
    num = sum(c1[k] * c2[k] for k in common)
    if num == 0:
        return 0.0
    den1 = math.sqrt(sum(v * v for v in c1.values()))
    den2 = math.sqrt(sum(v * v for v in c2.values()))
    return num / (den1 * den2) if den1 and den2 else 0.0


def find_similar_cases(
    *,
    target_id: str,
    target_text: str,
    candidates: list[dict],
    max_results: int = 5,
) -> list[dict]:
    """Finds semantically/lexically related or duplicate cases within the same tenant."""
    v_target = _char_ngrams(target_text, 3)
    scored: list[dict] = []
    for cand in candidates:
        if cand["id"] == target_id:
            continue
        sim = _cosine_similarity(v_target, _char_ngrams(cand["text"], 3))
        if sim >= 0.30:
            scored.append({
                "id": cand["id"],
                "public_number": cand["public_number"],
                "status": cand["status"],
                "department_id": cand.get("department_id"),
                "similarity_pct": round(sim * 100, 1),
                "relation_type": "potential_duplicate" if sim >= 0.78 else "related_pattern",
            })
    scored.sort(key=lambda x: x["similarity_pct"], reverse=True)
    return scored[:max_results]


def detect_systemic_hotspots(db: Session, organization_id: str, days_window: int = 30) -> list[dict]:
    """Aggregates recent complaints by (department, category) to surface process-level risk hotspots."""
    cutoff = utc_now() - timedelta(days=days_window)
    rows = db.query(Complaint).filter(Complaint.organization_id == organization_id).all()
    recent = []
    for r in rows:
        ca = r.created_at if r.created_at.tzinfo else r.created_at.replace(tzinfo=timezone.utc)
        if ca >= cutoff and r.status not in ("rejected_with_reason", "duplicate"):
            recent.append(r)

    depts = {d.id: d for d in db.query(Department).filter(Department.organization_id == organization_id).all()}
    cats = {c.id: c for c in db.query(ComplaintCategory).filter(ComplaintCategory.organization_id == organization_id).all()}
    existing_risk_depts = {
        rk.department_id
        for rk in db.query(RiskRegister).filter(
            RiskRegister.organization_id == organization_id,
            RiskRegister.status == "active",
        ).all()
        if rk.department_id
    }

    buckets: Counter = Counter()
    for r in recent:
        if r.department_id:
            buckets[(r.department_id, r.category_id)] += 1

    hotspots: list[dict] = []
    for (dept_id, cat_id), cnt in buckets.most_common(10):
        if cnt < 2:
            continue
        d = depts.get(dept_id)
        c = cats.get(cat_id)
        hotspots.append({
            "department_id": dept_id,
            "department_name_uz": d.name_uz if d else dept_id,
            "department_name_ru": d.name_ru if d else dept_id,
            "department_name_en": d.name_en if d else dept_id,
            "category_id": cat_id,
            "category_name_uz": c.name_uz if c else cat_id,
            "category_name_ru": c.name_ru if c else cat_id,
            "category_name_en": c.name_en if c else cat_id,
            "recent_count": cnt,
            "window_days": days_window,
            "severity": "hotspot" if cnt >= 3 else "watch",
            "linked_in_risk_register": dept_id in existing_risk_depts,
        })
    return hotspots


def scrub_image_exif(raw_bytes: bytes, mime_type: str) -> tuple[bytes, bool]:
    """Re-encodes PNG/JPEG pixel data without EXIF/GPS/camera metadata to protect whistleblower anonymity."""
    if mime_type not in ("image/jpeg", "image/png"):
        return raw_bytes, False
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            mode = img.mode if img.mode in ("RGB", "RGBA", "L") else "RGB"
            converted = img.convert(mode)
            clean_img = Image.new(converted.mode, converted.size)
            clean_img.paste(converted)
            out = io.BytesIO()
            fmt = "JPEG" if mime_type == "image/jpeg" else "PNG"
            if fmt == "JPEG" and clean_img.mode == "RGBA":
                clean_img = clean_img.convert("RGB")
            clean_img.save(out, format=fmt, quality=90)
            return out.getvalue(), True
    except Exception:
        return raw_bytes, False
