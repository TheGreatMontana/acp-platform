# UACP — Security, Privacy & Legal Compliance Baseline

## 1. Immediate Critical Findings in Current Workspace (Must Fix Before Any Deployment)

| Severity | Finding | Location | Required Remediation |
|---|---|---|---|
| **CRITICAL** | Live Telegram `BOT_TOKEN` (`[REDACTED_LEGACY_BOT_TOKEN]) and `ADMIN_ID` hardcoded in plaintext | `ai_anticorrupt_v2/.env`, `.env.example`, `docker-compose.yml`, `ai_anticorrupt_project_by_tgm.zip` | Revoke token via BotFather immediately; remove real secrets from all example/compose files and archives before Git init. |
| **CRITICAL** | Spoofable authorization header (`X-Admin-Role`) trusted directly by backend | `ai_anticorrupt_v2/app/main.py` | Replace with server-verified signed `HttpOnly` session cookies / short-lived JWT + server-side RBAC lookup. |
| **CRITICAL** | Hardcoded weak passwords (`"123"`) in source code | `ai_anticorrupt_v2/app/main.py` | Remove hardcoded credentials; enforce Argon2id password hashing + strong password policy + MFA for privileged roles. |
| **HIGH** | Plaintext tracking code stored in `complaints` table | `ai_anticorrupt_v2/app/main.py` | Store only cryptographic hash of high-entropy tracking secret in `anonymous_tracking_credentials`; display secret once. |
| **HIGH** | System Administrator (`superadmin`) can read all confidential complaints | `ai_anticorrupt_v2/app/main.py` | Enforce ТЗ Section 2 & 13: separate `admin` (user/system config) from `anticorruption_unit` (case contents). |
| **MEDIUM** | Over-promising "100% Anonim" without technical disclosure | `ai_anticorrupt_v2/app/templates/portal.html` | Replace with honest disclosure explaining technical limits (network/proxy logs, metadata in attachments) using lawyer-approved wording. |

---

## 2. Authentication, Sessions & Access Control
- **Transport:** Enforce TLS/HTTPS end-to-end with HSTS, `Secure`, `HttpOnly`, `SameSite=Lax/Strict` cookies.
- **Passwords:** Argon2id hashing (`passlib` / `argon2-cffi`); minimum 12 characters for staff/privileged accounts.
- **MFA:** Mandatory TOTP-based MFA for `anticorruption_unit`, `management`, `admin`, and `auditor` roles.
- **Authorization:** Deny-by-default server-side RBAC + object-level authorization checks on every endpoint to prevent IDOR and horizontal/vertical privilege escalation.
- **CSRF / XSS / SQLi:** CSRF protection on state-changing cookie requests; parameterized SQLAlchemy ORM queries; strict Content-Security-Policy (CSP), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`.

---

## 3. Anonymity & Whistleblower Data Minimization
- **Zero Identity Collection in Anonymous Mode:** Do not require account, name, phone, or email. If an authenticated user submits an anonymous report, **do not link `user_id` or session metadata** to the complaint.
- **IP & Metadata Minimization:** Strip reverse-proxy IP from anonymous complaint storage; do not store raw IPs in `complaints`. Warn users that uploaded files (DOCX/PDF/JPEG EXIF) may contain author/device metadata; strip EXIF/document metadata where technically safe or warn explicitly before upload.
- **Tracking Credential Security:** Generate >=128-bit cryptographically random secret (`secrets.token_urlsafe(16)`) paired with a non-sequential `public_number`. Show once to the user; store only salted hash in `anonymous_tracking_credentials` with brute-force lockout (`failed_attempts` / `locked_until`).
- **Identity Vault Separation:** For identified complaints, encrypt complainant PII (`complaint_identity_vault`) using application-level AEAD (Fernet/AES-GCM with managed key rotation) separate from case text.

---

## 4. Attachment Security
- Allowlist strictly approved MIME types & extensions (e.g., PDF, PNG, JPG, DOCX — exact list subject to university approval) verified via **magic bytes**, not filename alone.
- Enforce per-file and per-complaint size limits (e.g., 10 MB/file, 3 files/case default `[NEEDS DECISION]`).
- Store files outside webroot using random UUID storage keys; never execute uploaded files.
- Run antivirus/malware scanning (`ClamAV`) before marking `scan_status = 'clean'`; block download of `pending` or `quarantined` files.
- Serve downloads only through authenticated, RBAC-checked streaming endpoints with `Content-Disposition: attachment` and audit logging.

---

## 5. Logging, Audit Integrity & Re-Identification Protection
- **Zero Sensitive Data in Logs:** Application/access logs must **never** record passwords, session tokens, tracking secrets, complaint bodies, PII, or attachment contents.
- **Tamper-Evident Audit:** Record logins, sensitive case views, identity vault reads, attachment downloads, status/assignment/role changes, and exports in append-only `audit_logs` with sequential SHA-256 hash chaining (`prev_hash` -> `entry_hash`).
- **Anomaly Alerts:** Trigger `security_events` on repeated failed logins, brute-force tracking-code guesses, mass case views/downloads, or unauthorized access attempts.
- **Public Analytics Anti-Re-Identification:** Suppress or aggregate department/category cells below a minimum count threshold (proposed safe default: `k >= 5` `[NEEDS DECISION]`) so no individual applicant or employee can be inferred from public charts.

---

## 6. Legal Review Prerequisite (Republic of Uzbekistan)
*This document is a technical specification, not a legal opinion.* Prior to pilot launch, Bukhara State University legal counsel must formally review and approve compliance with applicable editions of:
- Law of the Republic of Uzbekistan **"On Combating Corruption"**;
- Law of the Republic of Uzbekistan **"On Personal Data"** (including database localization/registration requirements);
- Law of the Republic of Uzbekistan **"On Conflict of Interest"**;
- Rules on handling citizen/student appeals, whistleblower protection, retention schedules, and exact false-allegation notice wording.
