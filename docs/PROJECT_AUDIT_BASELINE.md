# UACP — Project Audit Baseline Report (PHASE A — Read-Only)

- **Audit Date & Time:** `2026-12-18 20:57:00 +05:00`
- **Auditor Scope:** Strict read-only inspection of source code, database schema/migrations, configuration, deployment artifacts, tests, documentation, and presentation scripts in `c:\Programming\Antigravity\Corruption`.
- **Application Code Modified in Phase A:** **None (0 files)**.
- **Honest Overall Project Status:** **`DEVELOPMENT` / `SECURITY REVIEW REQUIRED` / `LEGAL REVIEW REQUIRED`** (NOT `PILOT CANDIDATE` and NOT `PRODUCTION READY`).

---

## 1. Existing Architecture

- **Active Application (`VERIFIED`):** Modular monolith consisting of:
  - **Backend:** Python `3.11.8`, FastAPI (`backend/app/main.py`), SQLAlchemy 2.x ORM (`backend/app/db/models.py`), Alembic (`backend/alembic/`), Argon2id password/secret hashing (`argon2-cffi`), Fernet symmetric encryption (`cryptography`), PyOTP TOTP MFA, Pillow image re-encoding for EXIF stripping.
  - **Frontend:** React 19, TypeScript, Vite 8 (`frontend/src/main.tsx` → `App.tsx`), Tailwind CSS v4, Lucide icons. Communicates with `/api/v1/*` via `fetch` (`frontend/src/api/client.ts`) using `credentials: 'include'` and double-submit `X-CSRF-Token`.
  - **Database (Actual Runtime):** SQLite (`sqlite:///./uacp_dev.db`) in development and Pytest (`VERIFIED`). PostgreSQL 16 is configured in `docker-compose.uacp.yml` and `backend/docker-compose.yml` (`UNVERIFIED` — PostgreSQL has **NOT** been booted or tested in this environment).
  - **Deployment Config:** `docker-compose.uacp.yml`, `backend/Dockerfile`, `frontend/Dockerfile`, `deploy/nginx.conf`, `deploy/backup_postgres.sh`, `deploy/restore_postgres.sh` (`UNVERIFIED` — Docker build/runtime and backup/restore scripts have **NOT** been executed).

---

## 2. Actual Directory Structure

### Active UACP Components (`VERIFIED`)
- `backend/app/main.py` — FastAPI entry point, CORS, CSRF/security headers middleware, lifespan DB bootstrap.
- `backend/app/core/config.py`, `security.py` — environment settings, fail-fast production validator, cryptographic helpers.
- `backend/app/db/session.py`, `models.py`, `seed.py` — SQLAlchemy engine/session, 19 ORM models, idempotent dev seeder (3 synthetic org contours: `buxdu`, `buxoro-viloyati`, `uz-respublika`).
- `backend/app/modules/` — `public_portal/router.py`, `auth/deps.py`, `auth/router.py`, `intake/router.py`, `cases/router.py`, `governance/router.py`, `audit/service.py`, `intelligence/engine.py`.
- `backend/alembic/` — `env.py`, `versions/0001_initial_uacp.py`.
- `backend/tests/test_uacp_security_and_flows.py` — 9 Pytest integration tests (SQLite).
- `frontend/src/` — `main.tsx`, `App.tsx`, `index.css`, `api/client.ts`, `i18n/translations.ts`, `components/ArtShapes.tsx`, `components/PublicPortal.tsx`, `components/LoginView.tsx`, `components/WorkspaceApp.tsx`, plus unused Vite starter `App.css` and `src/assets/*`.
- `frontend/public/art/` — `buxdu-civic-hero.jpg`, `cryptographic-vault-art.jpg`.
- `deploy/` & root — `docker-compose.uacp.yml`, `deploy/nginx.conf`, `deploy/backup_postgres.sh`, `deploy/restore_postgres.sh`, `run_uacp.bat`.
- `docs/` — 21 markdown documents (`PROJECT_OVERVIEW.md` through `RELEASE_CHECKLIST.md`).
- Presentation & audit helpers — `build_uacp_presentation.py`, `UACP_BuxDU_Taqdimot.pptx`, `UACP_HIMOYA_REJASI_885U.md`, `UACP_FULL_PROJECT_FOR_GPT_AUDIT.txt`.

### Obsolete / Duplicated / Legacy Prototype Artifacts Present in Workspace Root (`VERIFIED`)
- `ai_anticorrupt_v2/` (old FastAPI + Telegram bot prototype — **contains plaintext Telegram `BOT_TOKEN` in `.env`, `.env.example`, `docker-compose.yml`**).
- `unishield-ai/` (abandoned prototype folder).
- `ai_anticorrupt_project_by_tgm.zip` (122 MB archive of legacy prototype).
- `ShaffofOTM_Demo.html`, `ShaffofOTM_Taqdimot.pptx`, `AI_AntiCorruption_2.0_Taqdimot.pptx`, `AI_ANTICORRUPTION_SYSTEM.pptx`, `build_presentation.py`, `build_v2_presentation.py`, `HIMOYA_REJASI.md`.

---

## 3. Existing Modules & Responsibilities

| Module | Source File | Responsibility | Status |
|---|---|---|---|
| Public Portal | `backend/app/modules/public_portal/router.py` | Multi-tenant metadata, news/FAQ, `k=5` anonymized stats, published reports, network overview | `VERIFIED` (SQLite) |
| Auth & Cabinet | `backend/app/modules/auth/router.py`, `deps.py` | Session cookie/Bearer auth, TOTP MFA, RBAC permission guard, applicant cabinet, notifications | `PARTIALLY VERIFIED` (defects found: DEF-01, DEF-06) |
| Intake & Tracking | `backend/app/modules/intake/router.py` | Anonymous & identified intake, Argon2id tracking verify/messages/attachments, advisory preview | `PARTIALLY VERIFIED` (defects found: DEF-03, DEF-08) |
| Case Management | `backend/app/modules/cases/router.py` | Case list/detail, Smart COI assignment, state-machine status transitions, notes/messages, identity vault reveal, file upload/download | `PARTIALLY VERIFIED` (defects found: DEF-06) |
| Governance & Admin | `backend/app/modules/governance/router.py` | Risk register (`5×5`), action plans/measures, executive analytics, isolated admin CRUD, auditor logs/chain/CSV export | `PARTIALLY VERIFIED` (defects found: DEF-03, DEF-08) |
| Audit Service | `backend/app/modules/audit/service.py` | Hash-chained `AuditLog` writes, `SecurityEvent` logging, chain verification | `PARTIALLY VERIFIED` (limitations: DEF-07) |
| Intelligence Engine | `backend/app/modules/intelligence/engine.py` | Rule-based advisory completeness/urgency/category hints, 3-gram cosine similarity, 30-day hotspot aggregation, Pillow EXIF scrubber | `VERIFIED` (rule-based, `advisory_only=True`) |

---

## 4. Database Structure & Migration Status

- **ORM Tables (`VERIFIED` in `backend/app/db/models.py`):** 19 tables: `organizations`, `departments`, `roles`, `permissions`, `role_permissions`, `users`, `user_roles`, `user_sessions`, `complaint_categories`, `complaints`, `anonymous_tracking_credentials`, `complaint_identity_vault`, `complaint_assignments`, `complaint_status_history`, `complaint_messages`, `complaint_attachments`, `risk_register`, `risk_assessments`, `action_plans`, `preventive_measures`, `public_content`, `public_reports`, `audit_logs`, `security_events`, `notifications`, `system_settings` (26 SQLAlchemy classes total).
- **Migration Status (`PARTIALLY VERIFIED` / `UNVERIFIED` on PostgreSQL):**
  - `backend/alembic/versions/0001_initial_uacp.py` calls `Base.metadata.create_all(bind=bind)` instead of explicit Alembic DDL (`op.create_table`).
  - `alembic upgrade head` and `alembic downgrade base` have **NOT BEEN EXECUTED** against PostgreSQL 16 (`NOT EXECUTED`).
  - In `development`, `backend/app/main.py` calls `Base.metadata.create_all(bind=engine)` directly on startup.

---

## 5. API Endpoints (`VERIFIED` from Router Source)

- **Health:** `GET /health`
- **Public (`/api/v1/public/*`):** `GET /portal-meta`, `GET /network-overview`, `GET /content`, `GET /stats`, `GET /reports`
- **Auth & Cabinet (`/api/v1/*`):** `POST /auth/login`, `POST /auth/mfa/verify`, `POST /auth/logout`, `GET /auth/session`, `GET /me`, `POST /me/password`, `GET /me/complaints`, `GET /me/complaints/{id}`, `POST /me/complaints/{id}/messages`, `POST /me/complaints/{id}/attachments`, `GET /me/notifications`, `POST /me/notifications/{id}/read`
- **Intake & Tracking (`/api/v1/*`):** `POST /intake/anonymous`, `POST /intake/identified`, `POST /intake/preview-advisory`, `POST /tracking/verify`, `POST /tracking/messages`, `POST /tracking/attachments`
- **Case Management (`/api/v1/*`):** `GET /cases/assignees`, `GET /cases`, `GET /cases/{id}`, `GET /cases/{id}/identity`, `POST /cases/{id}/assign`, `POST /cases/{id}/status`, `POST /cases/{id}/notes`, `POST /cases/{id}/messages`, `POST /cases/{id}/attachments`, `GET /attachments/{id}/download`
- **Governance, Admin & Audit (`/api/v1/*`):** `GET /risks`, `POST /risks`, `POST /risks/{id}/assessments`, `GET /action-plans`, `POST /action-plans`, `POST /action-plans/measures`, `PATCH /action-plans/measures/{id}`, `GET /analytics/overview`, `GET /admin/users`, `POST /admin/users`, `PUT /admin/users/{id}/roles`, `GET /admin/departments`, `POST /admin/departments`, `GET /admin/categories`, `POST /admin/categories`, `GET /admin/settings`, `PATCH /admin/settings/{key}`, `GET /audit/logs`, `GET /audit/security-events`, `GET /audit/verify-chain`, `GET /audit/export`

---

## 6. Frontend Pages & Actual Functionality

| View / Tab | File | Actual Implemented Functionality | Gaps / Status |
|---|---|---|---|
| Public Home & Scale Switcher | `App.tsx`, `PublicPortal.tsx` | 3-tier org switcher (`buxdu`, `buxoro-viloyati`, `uz-respublika`), UZ/RU/EN switcher, news/FAQ cards | `VERIFIED` (browser checked) |
| Republic & Bukhara Tab | `PublicPortal.tsx` | Live contour cards from `/network-overview`, static 14-region Uzbekistan grid | `VERIFIED` (static region list; synthetic counts) |
| Submit Complaint | `PublicPortal.tsx` | Anonymous & identified submit, live advisory ring, EXIF-scrubbed file upload, one-time receipt | `PARTIALLY VERIFIED` — identified submit fails (`400`) if user switches `orgSlug` away from own org (DEF-08) |
| Track Complaint | `PublicPortal.tsx` | Verify public number + secret, status history, replies, anonymous file upload | `VERIFIED` |
| Public Statistics | `PublicPortal.tsx` | `k=5` suppressed total + formatted published report cards | `VERIFIED` |
| Login & MFA | `LoginView.tsx` | Email/password login, 6-digit TOTP MFA, dev quick-fill accounts & dev TOTP hint | `VERIFIED` (dev mode) |
| Workspace (Cabinet, Cases, Risks, Plans, Analytics, Admin, Audit, Notifications) | `WorkspaceApp.tsx` | Core flows work, **but 9 backend endpoints have NO UI** (risk reassessment, create action plan/measure, edit user roles, create dept/category, edit settings, view security events, change password, mark notification read) | `PARTIALLY VERIFIED` (DEF-08) |

---

## 7. Authentication & Authorization Implementation

- **Password & Secret Hashing (`VERIFIED`):** Argon2id (`time_cost=2, memory_cost=65536, parallelism=2`) in `backend/app/core/security.py`.
- **Sessions (`PARTIALLY VERIFIED`):** Random 32-byte token hashed with HMAC-SHA256 in `user_sessions`; HttpOnly `uacp_session` cookie + double-submit `uacp_csrf` cookie. **Defect:** `verify_mfa` does not check `sess.expires_at` and does not rotate `pending_token`; `change_password` does not revoke existing sessions (DEF-01).
- **MFA Enforcement (`PARTIALLY VERIFIED`):** `get_current_auth` rejects unverified MFA sessions with `403`. **Defect:** `/auth/mfa/verify` lacks per-session brute-force lockout (DEF-01).
- **CSRF (`VERIFIED`):** Middleware in `main.py` enforces `hmac.compare_digest` double-submit CSRF on cookie-authenticated state-changing requests (only `Bearer ` header bypasses cookie CSRF).
- **RBAC & Isolation (`VERIFIED` on core endpoints; `PARTIALLY VERIFIED` on foreign-key tenant scoping):**
  - `admin` is blocked (`403`) from `/api/v1/cases`.
  - `management` is blocked (`403`) from `/api/v1/cases`.
  - `auditor` is blocked (`403`) from `/api/v1/admin/*` and case mutation routes.
  - `caseworker` is blocked (`403`) from unassigned cases and `/identity`.
  - **Defect:** `department_id`, `risk_id`, `owner_user_id`, `parent_id` are not tenant-validated on several `POST` endpoints (DEF-03).

---

## 8. Security Mechanisms Audit

| Area | Actual Implementation | Verified Status & Limitations |
|---|---|---|
| Field Encryption | `cryptography.fernet.Fernet` (**AES-128-CBC + HMAC-SHA256**) | `VERIFIED` — **CONTRADICTS** UI/PPTX claims of `AES-256-GCM` (DEF-02) |
| Anonymous Intake | `submitted_by_user_id=NULL`, no `ComplaintIdentityVault` row, `client_ip=None` in audit, Argon2id secret hash, 5-attempt lockout | `PARTIALLY VERIFIED` — **Not complete anonymity**: `deploy/nginx.conf` logs raw client IPs in default access logs; external Google Fonts in `index.html` leak visitor IP/metadata to Google (DEF-04, DEF-05) |
| File Uploads | MIME whitelist (`PDF/PNG/JPEG/TXT`), magic-byte header check, 10 MB size cap, UUID filename outside webroot, Pillow EXIF re-encode | `PARTIALLY VERIFIED` — No ClamAV malware scan (`scan_status="clean"` hardcoded); `GET /me/complaints/{id}` leaks internal attachment filenames (DEF-06) |
| Audit Log Chain | SHA-256 `prev_hash → entry_hash`, `threading.Lock()` + Postgres `with_for_update()` | `PARTIALLY VERIFIED` — **Tamper-evident only, NOT immutable & NOT blockchain**: DB admin with `UPDATE`/`DELETE` rights can rewrite the chain; Postgres lock untested (DEF-07) |
| Rate Limiting | In-memory Python `dict` (`RateLimiter`) | `PARTIALLY VERIFIED` — Breaks across `--workers 2` in `docker-compose.uacp.yml` and collapses behind Nginx proxy IP (DEF-04) |

---

## 9. Existing Automated Tests

- **Command:** `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -v` (in `c:\Programming\Antigravity\Corruption\backend`)
- **Environment:** Windows, Python `3.11.8`, `pytest 9.2.0`, isolated temp **SQLite** database (`sqlite:///...`)
- **Date & Time:** `2026-12-18 20:57:00 +05:00`
- **Results:** **9 collected, 9 passed, 0 failed, 0 skipped** (`6.34s`, 1 `StarletteDeprecationWarning`)
- **PostgreSQL 16 Used:** **NO (`NOT EXECUTED`)**
- **Frontend Unit/Component Tests:** **`NOT EXECUTED`** (no Vitest/Jest/Playwright test suite exists in `frontend/`)
- **Browser E2E Automated Test Suite:** **`NOT EXECUTED`** (manual/ad-hoc browser subagent checks were run in dev mode, not repeatable CI Playwright tests)

---

## 10. Build & Runtime Status

- **Frontend TypeScript + Vite Build (`VERIFIED` at `2026-12-18 20:57 +05:00`):** `npm run build` (`tsc -b && vite build`, Node `v24.16.0`) exited `0` in `513ms` (`dist/` generated). Note: a passing TS build does not prove UI functional completeness.
- **Dev Runtime (`VERIFIED`):** Uvicorn (`127.0.0.1:8000`) + Vite dev server (`127.0.0.1:5173`) run locally on SQLite.
- **Docker Compose / Production Runtime (`NOT EXECUTED`):** Never built or booted in this environment.

---

## 11. Confirmed Defects

| ID | Severity | Defect Summary | Evidence (File & Line) |
|---|---|---|---|
| **DEF-01** | **CRITICAL** | `/api/v1/auth/mfa/verify` never checks `sess.expires_at`, lacks per-session MFA brute-force lockout/revocation, and reuses `pending_token` instead of rotating session token; `/api/v1/me/password` does not revoke existing sessions. | `backend/app/modules/auth/router.py:142-186, 252-270` |
| **DEF-02** | **CRITICAL** | Cryptographic misrepresentation: backend uses `Fernet` (`AES-128-CBC + HMAC-SHA256`), whereas UI (`App.tsx`, `PublicPortal.tsx`) and presentation (`build_uacp_presentation.py`) claim `AES-256-GCM`. | `backend/app/core/security.py:11,35-54`; `frontend/src/App.tsx:125`; `PublicPortal.tsx:660` |
| **DEF-03** | **HIGH** | Missing cross-tenant ownership checks on foreign keys (`department_id` in `submit_identified`, `create_risk`, `admin_create_user`; `risk_id`/`owner_user_id` in `create_measure`; `parent_id` in `admin_create_department`) + missing `record_audit` on `create_action_plan`, `create_measure`, `admin_create_department`, `admin_create_category`. | `backend/app/modules/intake/router.py:186-205`; `backend/app/modules/governance/router.py:153,264-294,437,529-547` |
| **DEF-04** | **HIGH** | In-memory `RateLimiter` splits state across `--workers 2` and keys on `request.client.host` (which becomes Nginx internal IP behind reverse proxy); `nginx.conf` logs raw client IPs by default. | `backend/app/modules/auth/deps.py:26-45`; `docker-compose.uacp.yml:34`; `deploy/nginx.conf:17-23` |
| **DEF-05** | **HIGH** | `deploy/nginx.conf` CSP (`default-src 'self'; style-src 'self' 'unsafe-inline'`) blocks external Google Fonts loaded in `frontend/index.html` (and external font requests leak visitor metadata to Google); `nginx.conf` has no TLS block; Alembic `0001_initial_uacp.py` uses `create_all` instead of explicit DDL. | `deploy/nginx.conf:10`; `frontend/index.html:7-13`; `backend/alembic/versions/0001_initial_uacp.py:18` |
| **DEF-06** | **HIGH** | `GET /api/v1/me/complaints/{id}` omits `visibility == "applicant_safe"` filter, leaking internal staff attachment filenames to applicants; `POST /me/complaints/{id}/attachments` lacks `record_audit` and rate limiting; `scan_status="clean"` is hardcoded without antivirus integration. | `backend/app/modules/auth/router.py:331,386-442`; `backend/app/modules/cases/router.py:588,628-644` |
| **DEF-07** | **MEDIUM** | Audit log `auth.mfa_verified` logs literal `actor_role="privileged"` instead of actual roles; `verify_audit_chain` loads all rows into memory; hash chain is tamper-evident only (not immutable against DB-level attacker). | `backend/app/modules/auth/router.py:175`; `backend/app/modules/audit/service.py:89-113` |
| **DEF-08** | **MEDIUM** | Identified complaint submission fails (`400`) if logged-in user switches portal `orgSlug` to another contour; 9 backend endpoints have no UI; `risk_owner` role exists in docs but not in `seed.py`; mixed UZ/RU/EN hardcoded strings in `WorkspaceApp.tsx`. | `frontend/src/components/PublicPortal.tsx:120-126`; `WorkspaceApp.tsx`; `backend/app/db/seed.py:45-69` |
| **DEF-09** | **HIGH** | Plaintext legacy Telegram `BOT_TOKEN` exists on disk inside `ai_anticorrupt_v2/.env`, `.env.example`, `docker-compose.yml`, and `ai_anticorrupt_project_by_tgm.zip`. | `ai_anticorrupt_v2/.env` (legacy prototype) |
| **DEF-10** | **HIGH** | Unverified financial/market/performance claims in `build_uacp_presentation.py` (`28 mln/yr`, `840 mln/yr`, `5-month payback`, `6x cheaper`, `3x faster`, `blockchain`) and outdated doc totals (`docs/QA_TEST_REPORT.md` says 8/8 vs 9/9). | `build_uacp_presentation.py:350-405`; `docs/QA_TEST_REPORT.md:10` |

---

## 12. Unverified Claims & Contradictions

1. **`AES-256-GCM` claim (`FAILED` — Contradicts Code):** Actual cipher is `Fernet` (`AES-128-CBC + HMAC-SHA256`).
2. **"Zero IP logging / Complete anonymity" (`UNVERIFIED` / `PARTIALLY FALSE`):** Application audit omits IP on anonymous intake, but Nginx default access logs and external Google Fonts CDN calls still expose client IPs.
3. **"PostgreSQL 16 + Alembic + Docker Production Ready" (`UNVERIFIED`):** Never executed against PostgreSQL 16 or Docker in this environment.
4. **"Blokcheyn tamoyilidagi xesh-zanjir / Immutable" (`FAILED`):** It is a local SHA-256 hash chain in a mutable SQL table, not a blockchain and not externally anchored.
5. **Commercial & Market Claims (`UNVERIFIED`):** Pricing (`28 mln so'm/yr`), revenue (`840 mln so'm/yr`), payback (`5 months`), `3x` processing speed, and `210+` target adoption figures in `build_uacp_presentation.py` have no verified sources or documented calculation models.
6. **Legal Compliance (`LEGAL REVIEW REQUIRED`):** Legal notices remain `[LEGAL REVIEW PENDING — DRAFT NOTICE]` with `UACP_LEGAL_NOTICES_APPROVED=false`; no qualified legal sign-off under Uzbekistan law has occurred.

---

## 13. Missing Functionality (Relative to Existing Backend/Docs)

- Per-session MFA expiry + lockout + session rotation on MFA elevation.
- Session revocation on password change (`POST /me/password`).
- Malware/AV scanning integration (ClamAV hook currently stubbed as `scan_status="clean"`).
- Distributed/PostgreSQL-backed rate limiter for multi-worker production.
- Self-hosted local fonts (removing third-party Google Fonts CDN dependency) + TLS config in `deploy/nginx.conf`.
- Frontend UI wiring for existing backend endpoints: password change, mark notification read, risk reassessment, create action plan/measure, edit user roles, create department/category, edit system settings, security events viewer.
- Dedicated `risk_owner` role in `seed.py` (or reconciliation of `docs/USER_ROLES_AND_PERMISSIONS.md`).
- Automated PostgreSQL integration tests and frontend automated tests (Vitest / Playwright).

---

## 14. Critical Risks & Pilot Blockers

1. **CRITICAL — MFA Session Hygiene (DEF-01):** Expired pending MFA sessions can still be verified and are not locked out per session.
2. **CRITICAL — Cryptographic & Anonymity Claim Mismatch (DEF-02, DEF-05):** Claiming `AES-256-GCM` and zero-IP anonymity while using `Fernet` (`AES-128-CBC`) and loading Google Fonts from third-party CDN.
3. **HIGH — Internal Attachment Filename Leak (DEF-06):** `GET /api/v1/me/complaints/{id}` exposes internal attachment names to applicants.
4. **HIGH — Cross-Tenant Foreign Key Validation Gaps (DEF-03):** Missing `organization_id` checks on several foreign keys in `intake` and `governance` routers.
5. **HIGH — Untested Production Stack (`NOT EXECUTED`):** PostgreSQL 16, Alembic migrations, Docker Compose, Nginx TLS, and backup/restore scripts have never been executed.
6. **HIGH — Unapproved Legal Notices:** `UACP_LEGAL_NOTICES_APPROVED=false` blocks production intake until university legal counsel approves the notices.
7. **HIGH — Plaintext Legacy Token on Disk (DEF-09):** Legacy Telegram token in `ai_anticorrupt_v2/` must be revoked and excluded from any repository push.
