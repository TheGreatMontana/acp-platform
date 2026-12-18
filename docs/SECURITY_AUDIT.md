# UACP — Application Security Audit (OWASP ASVS / Top 10)

**Date:** 2026-12-15  
**Scope:** `backend/` + `frontend/` (UACP v1 dev build) and workspace hygiene check.  
**Important:** Passing dev tests does **not** certify the system as production-ready; unresolved infrastructure and legal prerequisites are listed in Section 3.

---

## 1. Controls Verified in UACP (`backend/` + `frontend/`)

| OWASP Area | Control Implemented | Verification |
|---|---|---|
| **A01 Broken Access Control / IDOR** | Server-side deny-by-default RBAC (`require_permission`), object-level `_assert_case_access`, System Admin isolated from case contents, Management isolated from case details, Student isolated to own cases | Verified via Pytest (`403`/`404` assertions) |
| **A02 Cryptographic Failures** | Argon2id password & tracking-secret hashing; Fernet AEAD encryption for `description_enc`, `identity_payload_enc`, `body_enc`, `mfa_secret_enc`; HMAC-SHA256 session token & IP hashing; SHA-256 audit hash chaining | Verified via DB inspection in Pytest |
| **A03 Injection** | SQLAlchemy 2.x parameterized ORM queries + Pydantic v2 schema validation; React auto-escaping (no `dangerouslySetInnerHTML`) | Code review + test suite |
| **A07 Auth & MFA** | Server-side revocable `user_sessions` (`HttpOnly`, `SameSite=Lax`), TOTP MFA required for privileged roles (`admin`, `auditor`, `management`, `anticorruption_unit`), login/MFA/tracking rate limits + tracking brute-force lockout | Verified via Pytest (`401`/`403`/`429`) |
| **A08 Software & Data Integrity** | Append-only `audit_logs` with sequential SHA-256 hash chain + `/api/v1/audit/verify-chain`; immutable `complaint_status_history` | Verified via Pytest |
| **File Upload Security** | Allowlisted MIME types (`PDF/PNG/JPEG/TXT`) + magic-byte signature verification + size limit + sanitized filename + non-webroot UUID storage + `scan_status == 'clean'` download gate | Verified via Pytest (spoofed PDF rejected 400) |
| **Security Headers** | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, `Cache-Control: no-store` on `/api/v1/*` | Middleware verified in `backend/app/main.py` |

---

## 2. Open Security Findings & Remediations Required Before Production

| ID | Severity | Finding | Required Action |
|---|---|---|---|
| **SEC-01** | **CRITICAL (Workspace Legacy)** | Exposed Telegram `BOT_TOKEN` still exists inside archived `ai_anticorrupt_v2/.env`, `.env.example`, `docker-compose.yml`, and `ai_anticorrupt_project_by_tgm.zip`. | Owner MUST revoke token via `@BotFather` and purge from files/history before any Git push. |
| **SEC-02** | **HIGH (Prod Config)** | `backend/app/core/config.py` includes a dev fallback `secret_key` and derives a dev Fernet key when `UACP_ENCRYPTION_KEY` is unset. | Enforce startup failure when `UACP_ENV=production` if `UACP_SECRET_KEY` or `UACP_ENCRYPTION_KEY` is missing or weak; set `UACP_COOKIE_SECURE=true` behind TLS. |
| **SEC-03** | **HIGH (File Malware Scan)** | `upload_attachment` currently marks validated files `scan_status="clean"` in dev without an external ClamAV daemon. | Connect real ClamAV (`clamd`) async scan worker in production; keep uploads `pending` until verified clean. |
| **SEC-04** | **MEDIUM (Rate Limiting)** | In-memory `RateLimiter` resets on process restart and does not share state across multiple workers. | Configure Redis-backed rate limiting + reverse-proxy rate limits (`Nginx`/`Caddy`) for multi-worker production. |
| **SEC-05** | **MEDIUM (CSRF)** | Cookie-authenticated state-changing endpoints rely on `SameSite=Lax` + CORS origin restriction. | Add double-submit or synchronizer CSRF token middleware before production rollout. |
| **SEC-06** | **LOW (Dev Quick-Fill)** | `LoginView.tsx` renders synthetic `DEV_ACCOUNTS` quick-fill buttons. | Conditionally hide when `meta.environment === 'production'` (and never seed dev accounts in production). |
