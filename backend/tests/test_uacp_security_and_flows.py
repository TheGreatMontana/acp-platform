"""UACP Backend Automated Functional, Privacy & Security Test Suite (Pytest)."""
import os
import sys
import tempfile

import pyotp
import pytest
from fastapi.testclient import TestClient

# Point to isolated temp DB & storage before importing app
_tmp = tempfile.mkdtemp(prefix="uacp_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_tmp, 'test.db')}"
os.environ["UACP_STORAGE_DIR"] = os.path.join(_tmp, "storage_private")
os.environ["UACP_ENV"] = "development"

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.db.models import AnonymousTrackingCredential, Complaint, ComplaintIdentityVault, User  # noqa: E402
from app.db.seed import DEV_TOTP_SECRET  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.main import app, bootstrap_database  # noqa: E402
from app.modules.auth.deps import rate_limiter  # noqa: E402


@pytest.fixture(scope="module")
def client():
    bootstrap_database()
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def reset_limits():
    rate_limiter.reset()


def _login(client: TestClient, email: str, password: str, mfa: bool = False) -> dict:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    data = r.json()
    if mfa:
        assert data["mfa_required"] is True
        code = pyotp.TOTP(DEV_TOTP_SECRET).now()
        r2 = client.post("/api/v1/auth/mfa/verify", json={"pending_token": data["pending_token"], "code": code})
        assert r2.status_code == 200, r2.text
        token = r2.json()["access_token"]
    else:
        assert data["mfa_required"] is False
        token = data["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_public_portal_and_k_anonymity_suppression(client: TestClient):
    meta = client.get("/api/v1/public/portal-meta")
    assert meta.status_code == 200
    body = meta.json()
    assert body["organization"]["slug"] == "buxdu"
    assert body["modes"]["confidential"] is False
    assert "[LEGAL REVIEW PENDING" in body["legal_notice"]["uz"]
    assert len(body["categories"]) == 5

    stats = client.get("/api/v1/public/stats")
    assert stats.status_code == 200
    s = stats.json()
    assert s["privacy_threshold_k"] == 5
    assert s["department_breakdown_published"] is False
    assert s["total_suppressed"] is True
    assert s["total_complaints"] is None


def test_anonymous_submission_hashed_secret_and_lockout(client: TestClient):
    cat_id = client.get("/api/v1/public/portal-meta").json()["categories"][0]["id"]
    resp = client.post("/api/v1/intake/anonymous", json={
        "category_id": cat_id,
        "description": "Synthetic test report regarding unauthorized payment request during final exam.",
        "consent_acknowledged": True,
    })
    assert resp.status_code == 201, resp.text
    created = resp.json()
    pub_num = created["public_number"]
    secret = created["tracking_secret"]
    assert pub_num.startswith("UACP-")
    assert len(secret) >= 20

    # Verify DB stores NO plaintext secret and NO user_id or identity vault
    db = SessionLocal()
    try:
        comp = db.query(Complaint).filter(Complaint.public_number == pub_num).first()
        assert comp is not None
        assert comp.submitted_by_user_id is None
        assert db.query(ComplaintIdentityVault).filter(ComplaintIdentityVault.complaint_id == comp.id).first() is None
        cred = db.query(AnonymousTrackingCredential).filter(AnonymousTrackingCredential.complaint_id == comp.id).first()
        assert cred is not None
        assert secret not in cred.secret_hash
        assert cred.secret_hash.startswith("$argon2")
    finally:
        db.close()

    # Valid tracking check succeeds
    tr = client.post("/api/v1/tracking/verify", json={"public_number": pub_num, "tracking_secret": secret})
    assert tr.status_code == 200
    assert tr.json()["status"] == "new"

    # Brute-force wrong secret 5 times -> locked (429)
    for _ in range(5):
        bad = client.post("/api/v1/tracking/verify", json={"public_number": pub_num, "tracking_secret": "wrong-secret-attempt"})
        assert bad.status_code == 401
    locked = client.post("/api/v1/tracking/verify", json={"public_number": pub_num, "tracking_secret": secret})
    assert locked.status_code == 429


def test_mfa_enforcement_and_role_isolation(client: TestClient):
    # Privileged login without completing MFA must be rejected on protected endpoints
    r = client.post("/api/v1/auth/login", json={"email": "admin@demo.buxdu.uz", "password": "SysAdmin123!"})
    assert r.status_code == 200 and r.json()["mfa_required"] is True
    pending = {"Authorization": f"Bearer {r.json()['pending_token']}"}
    assert client.get("/api/v1/admin/users", headers=pending).status_code == 403

    # Full MFA login for System Admin
    admin_hdr = _login(client, "admin@demo.buxdu.uz", "SysAdmin123!", mfa=True)
    assert client.get("/api/v1/admin/users", headers=admin_hdr).status_code == 200
    # CRITICAL TЗ RULE: System Admin MUST NOT access confidential case contents
    assert client.get("/api/v1/cases", headers=admin_hdr).status_code == 403

    # Management sees aggregated analytics ONLY, NOT individual cases
    mgmt_hdr = _login(client, "rector@demo.buxdu.uz", "Management123!", mfa=True)
    assert client.get("/api/v1/analytics/overview", headers=mgmt_hdr).status_code == 200
    assert client.get("/api/v1/cases", headers=mgmt_hdr).status_code == 403

    # Auditor reads & verifies audit chain, CANNOT mutate cases or admin settings
    aud_hdr = _login(client, "auditor@demo.buxdu.uz", "SysAuditor123!", mfa=True)
    chain = client.get("/api/v1/audit/verify-chain", headers=aud_hdr)
    assert chain.status_code == 200
    assert chain.json()["intact"] is True
    assert client.get("/api/v1/admin/users", headers=aud_hdr).status_code == 403


def test_identified_case_lifecycle_coi_attachments_and_idor(client: TestClient):
    cat_id = client.get("/api/v1/public/portal-meta").json()["categories"][2]["id"]
    student_hdr = _login(client, "student@demo.buxdu.uz", "StudentPass123!", mfa=False)
    staff_hdr = _login(client, "staff@demo.buxdu.uz", "StaffPass123!", mfa=False)
    unit_hdr = _login(client, "unit@demo.buxdu.uz", "UnitOfficer123!", mfa=True)
    cw_hdr = _login(client, "caseworker@demo.buxdu.uz", "Caseworker123!", mfa=False)

    # Student submits identified complaint
    sub = client.post("/api/v1/intake/identified", headers=student_hdr, json={
        "category_id": cat_id,
        "description": "Synthetic identified test complaint about unfair grading procedure.",
        "consent_acknowledged": True,
    })
    assert sub.status_code == 201
    case_id = sub.json()["complaint_id"]

    # IDOR check: Another user (staff) CANNOT read student's complaint
    assert client.get(f"/api/v1/me/complaints/{case_id}", headers=staff_hdr).status_code == 404

    # Unassigned caseworker CANNOT view case before assignment
    assert client.get(f"/api/v1/cases/{case_id}", headers=cw_hdr).status_code == 403

    # Lookup caseworker user ID
    cw_id = client.get("/api/v1/me", headers=cw_hdr).json()["id"]

    # Assignment without COI check MUST fail (400)
    bad_assign = client.post(f"/api/v1/cases/{case_id}/assign", headers=unit_hdr, json={
        "assignee_user_id": cw_id,
        "coi_checked": False,
        "justification": "Testing COI block",
    })
    assert bad_assign.status_code == 400

    # Valid COI-checked assignment succeeds
    ok_assign = client.post(f"/api/v1/cases/{case_id}/assign", headers=unit_hdr, json={
        "assignee_user_id": cw_id,
        "coi_checked": True,
        "justification": "No conflict of interest with target unit.",
    })
    assert ok_assign.status_code == 200
    assert ok_assign.json()["status"] == "assigned"

    # Now assigned caseworker CAN view case, add internal note, and send applicant message
    assert client.get(f"/api/v1/cases/{case_id}", headers=cw_hdr).status_code == 200
    assert client.post(f"/api/v1/cases/{case_id}/notes", headers=cw_hdr, json={"body": "SECRET INTERNAL NOTE"}).status_code == 200
    assert client.post(f"/api/v1/cases/{case_id}/messages", headers=cw_hdr, json={"body": "Please provide exam date."}).status_code == 200

    # Student sees applicant message, NEVER sees internal note
    my_detail = client.get(f"/api/v1/me/complaints/{case_id}", headers=student_hdr).json()
    assert any("Please provide exam date." in m["body"] for m in my_detail["messages"])
    assert "SECRET INTERNAL NOTE" not in str(my_detail)

    # Identity Vault reveal: allowed for Anti-Corruption Unit, denied for Caseworker
    assert client.get(f"/api/v1/cases/{case_id}/identity", headers=cw_hdr).status_code == 403
    ident = client.get(f"/api/v1/cases/{case_id}/identity", headers=unit_hdr)
    assert ident.status_code == 200
    assert ident.json()["identity"]["email"] == "student@demo.buxdu.uz"

    # Attachment security: spoofed PDF rejected, valid PDF accepted & downloadable
    bad_file = client.post(
        f"/api/v1/cases/{case_id}/attachments",
        headers=cw_hdr,
        files={"file": ("evil.pdf", b"NOT_A_REAL_PDF_HEADER", "application/pdf")},
    )
    assert bad_file.status_code == 400

    good_file = client.post(
        f"/api/v1/cases/{case_id}/attachments",
        headers=cw_hdr,
        files={"file": ("evidence.pdf", b"%PDF-1.4 synthetic test content", "application/pdf")},
    )
    assert good_file.status_code == 201
    att_id = good_file.json()["id"]
    dl = client.get(f"/api/v1/attachments/{att_id}/download", headers=cw_hdr)
    assert dl.status_code == 200
    assert dl.content.startswith(b"%PDF-1.4")


def test_risk_matrix_continuous_l7_bands(client: TestClient):
    unit_hdr = _login(client, "unit@demo.buxdu.uz", "UnitOfficer123!", mfa=True)
    # Score 4*3=12 -> medium; 7*2 not valid (max 5); 5*3=15 -> high; 2*2=4 -> low
    r_med = client.post("/api/v1/risks", headers=unit_hdr, json={
        "process_name": "Synthetic Procurement Check",
        "risk_category": "Procurement",
        "description": "Synthetic risk entry to verify L7 continuous bands.",
        "root_cause": "Manual review",
        "potential_impact": "Budget inefficiency",
        "probability_score": 4,
        "impact_score": 3,
        "rationale": "4x3=12 must be medium",
    })
    assert r_med.status_code == 201
    assert r_med.json()["total_score"] == 12
    assert r_med.json()["overall_level"] == "medium"

    # Verify Audit Chain still 100% intact after all operations
    aud_hdr = _login(client, "auditor@demo.buxdu.uz", "SysAuditor123!", mfa=True)
    vc = client.get("/api/v1/audit/verify-chain", headers=aud_hdr).json()
    assert vc["intact"] is True
    assert vc["checked_entries"] >= 10


def test_production_config_fail_fast_and_csrf_and_session(client: TestClient):
    from app.core.config import Settings, validate_production_config

    # Production config MUST reject weak secret, SQLite, missing encryption key, or insecure cookies
    with pytest.raises(RuntimeError) as exc:
        validate_production_config(Settings(environment="production", database_url="sqlite:///./bad.db", cookie_secure=False))
    assert "UACP_SECRET_KEY" in str(exc.value)
    assert "PostgreSQL" in str(exc.value)
    assert "UACP_COOKIE_SECURE" in str(exc.value)

    # Clean 200 session check when unauthenticated (no 401 console spam)
    client.cookies.clear()
    st = client.get("/api/v1/auth/session")
    assert st.status_code == 200
    assert st.json()["authenticated"] is False

    # Double-submit CSRF enforcement on cookie-authenticated POST
    login_r = client.post("/api/v1/auth/login", json={"email": "student@demo.buxdu.uz", "password": "StudentPass123!"})
    assert login_r.status_code == 200
    csrf_cookie = client.cookies.get("uacp_csrf")
    assert csrf_cookie

    # Missing X-CSRF-Token header -> 403 Forbidden
    bad_csrf = client.post("/api/v1/auth/logout")
    assert bad_csrf.status_code == 403

    # Non-Bearer Authorization header MUST NOT bypass CSRF on cookie session (SEC-05 hardening)
    bypass_attempt = client.post("/api/v1/auth/logout", headers={"Authorization": "Basic ZmFrZTpmYWtl"})
    assert bypass_attempt.status_code == 403

    # Valid X-CSRF-Token header -> 200 OK
    good_csrf = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_cookie})
    assert good_csrf.status_code == 200
    client.cookies.clear()


def test_privileged_user_mfa_provisioning_and_login(client: TestClient):
    admin_hdr = _login(client, "admin@demo.buxdu.uz", "SysAdmin123!", mfa=True)
    create_r = client.post("/api/v1/admin/users", headers=admin_hdr, json={
        "email": "new.auditor@demo.buxdu.uz",
        "password": "NewAuditorPass123!",
        "full_name": "Provisioned Auditor",
        "role_codes": ["auditor"],
    })
    assert create_r.status_code == 201, create_r.text
    body = create_r.json()
    assert body["mfa_enabled"] is True
    enrolled_secret = body["mfa_enrollment_secret_once"]
    assert len(enrolled_secret) >= 26
    assert "otpauth://" in body["mfa_otpauth_uri_once"]

    # Newly created privileged user can immediately complete MFA login using provisioned secret
    l1 = client.post("/api/v1/auth/login", json={"email": "new.auditor@demo.buxdu.uz", "password": "NewAuditorPass123!"})
    assert l1.status_code == 200 and l1.json()["mfa_required"] is True
    otp_code = pyotp.TOTP(enrolled_secret).now()
    l2 = client.post("/api/v1/auth/mfa/verify", json={"pending_token": l1.json()["pending_token"], "code": otp_code})
    assert l2.status_code == 200, l2.text
    assert l2.json()["access_token"]
    client.cookies.clear()


def test_smart_intelligence_exif_scrubbing_coi_guard_and_state_machine(client: TestClient):
    import io
    from PIL import Image

    meta = client.get("/api/v1/public/portal-meta").json()
    cats = {c["code"]: c["id"] for c in meta["categories"]}
    dept_id = meta["departments"][0]["id"]

    # 1. Live intake advisory preview detects completeness, urgency & category mismatch
    adv = client.post("/api/v1/intake/preview-advisory", json={
        "category_code": "other",
        "has_department": True,
        "has_period": True,
        "has_attachment": False,
        "description": "Imtihondan o'tish uchun pora va pul talab qilishdi, bo'lmasa chetlatamiz deb tahdid qilindi 2026 dekabr.",
    })
    assert adv.status_code == 200
    adv_data = adv.json()
    assert adv_data["advisory_only"] is True
    assert adv_data["urgency_signal"] == "critical"
    assert adv_data["completeness_score"] >= 70
    assert adv_data["suggested_category_code"] in ("bribery_extortion", "pressure_retaliation")

    # 2. Submit two related complaints in the same department to trigger Similarity & Systemic Hotspot Radar
    c1 = client.post("/api/v1/intake/anonymous", json={
        "category_id": cats["bribery_extortion"],
        "department_id": dept_id,
        "event_period_text": "Dekabr 2026 yakuniy nazorat",
        "description": "Yakuniy nazorat imtihonida baho qo'yib berish uchun 500 ming so'm pul karta orqali so'raldi.",
        "consent_acknowledged": True,
    }).json()
    c2 = client.post("/api/v1/intake/anonymous", json={
        "category_id": cats["bribery_extortion"],
        "department_id": dept_id,
        "event_period_text": "Dekabr 2026 yakuniy imtihon",
        "description": "Yakuniy nazorat imtihonida baho qo'yish uchun 500 ming so'm pul karta raqamiga talab qilindi.",
        "consent_acknowledged": True,
    }).json()

    # 3. Upload JPEG containing EXIF tag via anonymous tracking -> EXIF stripped on disk
    img = Image.new("RGB", (24, 24), color=(20, 90, 140))
    exif = img.getexif()
    exif[0x010F] = "SecretPhoneCameraModel"  # Make tag
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif.tobytes())
    raw_with_exif = buf.getvalue()
    assert b"SecretPhoneCameraModel" in raw_with_exif

    up = client.post(
        "/api/v1/tracking/attachments",
        data={"public_number": c1["public_number"], "tracking_secret": c1["tracking_secret"]},
        files={"file": ("photo.jpg", raw_with_exif, "image/jpeg")},
    )
    assert up.status_code == 201, up.text
    assert up.json()["exif_metadata_stripped"] is True

    # Verify stored bytes no longer leak camera EXIF tag
    unit_hdr = _login(client, "unit@demo.buxdu.uz", "UnitOfficer123!", mfa=True)
    dl = client.get(f"/api/v1/attachments/{up.json()['id']}/download", headers=unit_hdr)
    assert dl.status_code == 200
    assert b"SecretPhoneCameraModel" not in dl.content

    # 4. Smart Triage Copilot & Duplicate/Pattern Similarity in Case Detail
    detail = client.get(f"/api/v1/cases/{c2['complaint_id']}", headers=unit_hdr).json()
    assert detail["advisory"]["advisory_only"] is True
    assert any(s["id"] == c1["complaint_id"] for s in detail["similar_cases"])

    # 5. Systemic Hotspot Radar in Executive Analytics
    analytics = client.get("/api/v1/analytics/overview", headers=unit_hdr).json()
    assert any(h["department_id"] == dept_id and h["recent_count"] >= 2 for h in analytics["systemic_hotspots"])

    # 6. Smart Conflict-of-Interest (COI) Guard: create caseworker in same department -> blocked without coi_notes
    admin_hdr = _login(client, "admin@demo.buxdu.uz", "SysAdmin123!", mfa=True)
    same_dept_cw = client.post("/api/v1/admin/users", headers=admin_hdr, json={
        "email": "dept.cw@demo.buxdu.uz",
        "password": "DeptCaseworker123!",
        "full_name": "Same Dept Caseworker",
        "department_id": dept_id,
        "role_codes": ["caseworker"],
    }).json()

    assignees = client.get(f"/api/v1/cases/assignees?complaint_id={c1['complaint_id']}", headers=unit_hdr).json()
    flagged = next(a for a in assignees if a["id"] == same_dept_cw["id"])
    assert flagged["coi_flag"] == "same_department_conflict"

    # Attempt assignment without coi_notes override -> 400
    coi_block = client.post(f"/api/v1/cases/{c1['complaint_id']}/assign", headers=unit_hdr, json={
        "assignee_user_id": same_dept_cw["id"],
        "coi_checked": True,
        "justification": "Assigning for review",
    })
    assert coi_block.status_code == 400

    # Assignment WITH explicit coi_notes (>=10 chars) succeeds & logs security override
    coi_override = client.post(f"/api/v1/cases/{c1['complaint_id']}/assign", headers=unit_hdr, json={
        "assignee_user_id": same_dept_cw["id"],
        "coi_checked": True,
        "coi_notes": "Independent sub-commission chair verified no reporting line overlap.",
        "justification": "Approved by compliance head with documented COI mitigation.",
    })
    assert coi_override.status_code == 200

    # 7. Strict Case Lifecycle State Machine: new -> closed is disallowed directly; assigned -> in_progress -> closed -> new is blocked
    assert client.post(f"/api/v1/cases/{c2['complaint_id']}/status", headers=unit_hdr, json={
        "to_status": "closed",
        "reason": "Trying illegal jump straight from new to closed",
    }).status_code == 400

    assert client.post(f"/api/v1/cases/{c1['complaint_id']}/status", headers=unit_hdr, json={
        "to_status": "in_progress",
        "reason": "Starting formal case verification.",
    }).status_code == 200
    assert client.post(f"/api/v1/cases/{c1['complaint_id']}/status", headers=unit_hdr, json={
        "to_status": "closed",
        "reason": "Verification completed and documented.",
    }).status_code == 200
    # Reopening terminal 'closed' case back to 'in_progress' MUST be rejected (400)
    assert client.post(f"/api/v1/cases/{c1['complaint_id']}/status", headers=unit_hdr, json={
        "to_status": "in_progress",
        "reason": "Attempting illegal transition out of closed state.",
    }).status_code == 400

    # Final Audit Hash-Chain check across all new operations
    aud_hdr = _login(client, "auditor@demo.buxdu.uz", "SysAuditor123!", mfa=True)
    chain = client.get("/api/v1/audit/verify-chain", headers=aud_hdr).json()
    assert chain["intact"] is True
    client.cookies.clear()


def test_republic_and_bukhara_multitenant_federation_isolation(client: TestClient):
    # 1. Verify all 3 multi-tenant contours exist: BuxDU, Bukhara Region, Republic of Uzbekistan
    net = client.get("/api/v1/public/network-overview")
    assert net.status_code == 200
    net_body = net.json()
    assert net_body["tenant_isolation_enforced"] is True
    assert net_body["republic_regions_supported"] == 14
    slugs = [c["slug"] for c in net_body["contours"]]
    assert "buxdu" in slugs and "buxoro-viloyati" in slugs and "uz-respublika" in slugs

    # 2. Fetch Republic contour metadata and submit an anonymous Republic-level complaint
    rep_meta = client.get("/api/v1/public/portal-meta?org_slug=uz-respublika").json()
    assert rep_meta["organization"]["slug"] == "uz-respublika"
    assert rep_meta["organization"]["tier"] == "republic"
    rep_cat_id = rep_meta["categories"][0]["id"]
    rep_dept_id = rep_meta["departments"][0]["id"]

    rep_sub = client.post("/api/v1/intake/anonymous", json={
        "organization_slug": "uz-respublika",
        "category_id": rep_cat_id,
        "department_id": rep_dept_id,
        "description": "Respublika miqyosidagi davlat xaridlari tenderida affillangan korxonaga noqonuniy ustunlik berildi.",
        "consent_acknowledged": True,
    })
    assert rep_sub.status_code == 201, rep_sub.text
    rep_case_id = rep_sub.json()["complaint_id"]

    # 3. Strict Multi-Tenant Isolation: Republic Officer sees it; BuxDU Officer & Regional Officer CANNOT!
    rep_hdr = _login(client, "republic.unit@demo.gov.uz", "UnitOfficer123!", mfa=True)
    reg_hdr = _login(client, "region.unit@demo.buxoro.uz", "UnitOfficer123!", mfa=True)
    buxdu_hdr = _login(client, "unit@demo.buxdu.uz", "UnitOfficer123!", mfa=True)

    assert client.get(f"/api/v1/cases/{rep_case_id}", headers=rep_hdr).status_code == 200
    assert client.get(f"/api/v1/cases/{rep_case_id}", headers=reg_hdr).status_code == 404
    assert client.get(f"/api/v1/cases/{rep_case_id}", headers=buxdu_hdr).status_code == 404
    client.cookies.clear()



