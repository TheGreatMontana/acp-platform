# UACP — Bug Report & Defect Tracker (PROMPT 05)

**Date:** 2026-12-15

## 1. Confirmed Defects Found & Fixed During Implementation/QA

| ID | Severity | Defect Description | Root Cause | Fix Applied & Re-Test |
|---|---|---|---|---|
| **BUG-01** | High | Token precedence bug in `backend/app/modules/auth/deps.py`: `uacp_session` cookie took precedence over explicit `Authorization: Bearer` header, causing multi-user `TestClient` sessions to authenticate as the last cookie holder. | `_extract_token` checked cookie before `Authorization` header. | Prioritized explicit `Authorization: Bearer` header over cookie in `deps.py`. Re-tested: `test_identified_case_lifecycle_coi_attachments_and_idor` **PASSED** (IDOR returns 404). |
| **BUG-02** | Medium | `pyotp` emitted `InsecureSecretWarning` during MFA tests. | `DEV_TOTP_SECRET` was 80-bit (`16` Base32 chars). | Upgraded `DEV_TOTP_SECRET` to 160-bit (`32` Base32 chars). Re-tested: warning eliminated. |
| **BUG-03** | Low | TypeScript `tsc -b` failed on 8 type-only imports (`TS1484`) and 2 unused `React` imports (`TS6133`). | Vite `react-ts` template enables `verbatimModuleSyntax`. | Updated to `import type { ... }` and removed unused imports. Re-tested: `npm run build` **PASSED** (0 errors). |
| **BUG-04** | Critical | CSRF bypass on cookie-authenticated endpoints when a non-Bearer `Authorization` header (e.g. `Authorization: Basic ...`) was supplied. | `main.py` checked `"authorization" not in request.headers` while `deps.py` only extracted `Bearer ` tokens and otherwise fell back to `uacp_session`. | Restricted CSRF exemption strictly to `Bearer ` headers and enforced constant-time `hmac.compare_digest`. Re-tested: `test_production_config_fail_fast_and_csrf_and_session` **PASSED**. |
| **BUG-05** | High | Admin-provisioned privileged users (`POST /admin/users` and `PUT /admin/users/{id}/roles`) lacked an encrypted TOTP secret (`mfa_secret_enc = None`), locking them out of MFA login. | `admin_create_user` set `mfa_enabled` without generating `totp_secret`. | Auto-provisioned 160-bit TOTP secret + one-time enrollment URI on create/role-upgrade. Re-tested: `test_privileged_user_mfa_provisioning_and_login` **PASSED**. |
| **BUG-06** | High | Concurrent audit log writes could fork `prev_hash` chain; `PATCH /action-plans/measures/{id}` lacked tenant scoping and audit logging; case statuses allowed arbitrary backward transitions out of `closed`. | Missing row/thread serialization, missing `ActionPlan` tenant join, and missing `ALLOWED_TRANSITIONS` state machine. | Added `threading.Lock` + `Organization` `with_for_update()` lock in `record_audit()`, tenant join + audit log on measure updates, and strict `ALLOWED_TRANSITIONS` + Smart COI Guard. Re-tested: 8/8 Pytest **PASSED**. |

---

## 2. Resolved Former Open Items & Remaining Pilot Pre-Launch Tasks
- **OPEN-01 (RESOLVED):** Full Admin CRUD forms, COI-checked assignment + Smart COI override UI, attachment uploads (staff + anonymous + student cabinet with EXIF scrubbing), clickable Student Cabinet, Smart Triage Copilot, Systemic Hotspot Radar, and clean Public Report cards are now implemented in `frontend/`.
- **OPEN-02 (RESOLVED in Code, Pending Live Postgres Container Run):** Initial Alembic migration `backend/alembic/versions/0001_initial_uacp.py` and `docker-compose.uacp.yml` are created; run `alembic upgrade head` against live PostgreSQL 16 during pilot staging deployment.
- **OPEN-03 (RESOLVED):** Added `GET /api/v1/auth/session` returning clean `200 { authenticated: false }` with zero 401 console noise.
