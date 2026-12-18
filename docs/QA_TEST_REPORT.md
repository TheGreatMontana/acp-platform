# UACP — QA Test Report (PROMPT 05)

**Date:** 2026-12-15  
**Scope:** New UACP Modular Monolith (`backend/` + `frontend/`) running on synthetic development fixtures only.

---

## 1. Automated Backend Tests (`Pytest`)
Command: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -v` inside `backend/`  
**Result:** **8 / 8 PASSED** (`6.34s`)

| Test Case | Coverage | Result |
|---|---|---|
| `test_public_portal_and_k_anonymity_suppression` | Portal metadata, BuxDU org, confidential flag off, draft legal notice, 5 categories (incl. `other`), `k=5` public stats suppression | **PASS** |
| `test_anonymous_submission_hashed_secret_and_lockout` | Anonymous intake without login, zero plaintext secret in DB (Argon2id hash verified), zero `user_id`/identity vault, valid verify (200), 5x invalid verify -> lockout (429) | **PASS** |
| `test_mfa_enforcement_and_role_isolation` | Privileged MFA gate (403 before TOTP), System Admin denied `/api/v1/cases` (403), Management sees analytics (200) & denied `/api/v1/cases` (403), Auditor verifies hash chain (`intact: true`) & denied admin routes (403) | **PASS** |
| `test_identified_case_lifecycle_coi_attachments_and_idor` | Identified intake + encrypted identity vault, cross-user IDOR blocked (404), unassigned caseworker blocked (403), COI=false assignment blocked (400), COI=true assignment succeeds, internal notes hidden from student, audited identity reveal, spoofed PDF magic-byte rejected (400), valid PDF uploaded & downloaded | **PASS** |
| `test_risk_matrix_continuous_l7_bands` | Continuous L7 risk scoring (`4x3=12 -> medium`, `High 13–25`), audit hash chain verified intact | **PASS** |
| `test_production_config_fail_fast_and_csrf_and_session` | Production fail-fast validation, clean `200` unauthenticated session check, double-submit CSRF cookie check + non-Bearer `Authorization` CSRF bypass prevention (403) | **PASS** |
| `test_privileged_user_mfa_provisioning_and_login` | Admin provisioning of MFA-required role returns one-time TOTP secret & URI and allows immediate TOTP MFA login | **PASS** |
| `test_smart_intelligence_exif_scrubbing_coi_guard_and_state_machine` | Live intake advisory completeness/urgency/category mismatch, JPEG EXIF camera metadata scrubbing on anonymous upload, Smart Triage Copilot & 3-gram cosine duplicate/pattern detector, 30-day Systemic Hotspot Radar, Smart COI same-department block & documented override, strict `ALLOWED_TRANSITIONS` lifecycle state machine, intact SHA-256 audit chain | **PASS** |

---

## 2. Frontend Typecheck & Production Build
Command: `npm run build` (`tsc -b && vite build`) inside `frontend/`  
**Result:** **PASS** (0 TypeScript errors, 540ms build, `dist/` generated cleanly).

---

## 3. End-to-End Live Browser Verification (`http://127.0.0.1:5173` -> `http://127.0.0.1:8000`)
Viewport: `1440x900` | Console Errors: **0**

| Scenario | Verified Evidence | Result |
|---|---|---|
| Public Portal & Trilingual i18n (`UZ` / `RU` / `EN`) | Amber `DEV/SYNTHETIC` banner rendered; switching `RU`, `EN`, `UZ` updated headings & controls cleanly | **PASS** |
| Anonymous Submission + Legal Draft Notice | `[LEGAL REVIEW PENDING — DRAFT NOTICE]` displayed; synthetic report created `UACP-2026-TE72L3DR` | **PASS** |
| One-Time Secret Receipt & Tracking | Secret shown once; `POST /api/v1/tracking/verify` returned HTTP 200 with status `new` | **PASS** |
| Public Statistics `k=5` Suppression | Displayed `k=5 (DEV_DEFAULT) • Dept hidden` and `< 5` privacy suppression message | **PASS** |
| Student Login & Role Isolation | Signed in as `student@demo.buxdu.uz`; cabinet rendered only `My Complaints` and `Notifications` | **PASS** |

---

## 4. Remaining QA Items Before Pilot
- Execute full Pytest suite against a live **PostgreSQL 16** container (`docker compose up`) and run Alembic `upgrade head` / `downgrade` checks.
- Add automated frontend component/E2E tests (Vitest + Playwright) and mobile viewport (`375x812`) regression pass.
- Test backup & restore drill (`pg_dump` -> clean PostgreSQL restore -> audit chain verification).
