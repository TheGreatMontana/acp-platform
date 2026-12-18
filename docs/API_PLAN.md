# UACP — API Plan (REST / OpenAPI v1)

**Base Prefix:** `/api/v1`  
**Contract:** FastAPI + Pydantic v2 schemas with auto-generated OpenAPI documentation (`/api/v1/openapi.json` restricted to non-production or authenticated dev environments).  
**Security Rule:** Every non-public endpoint enforces server-side authentication, tenant scoping, RBAC, and object-level checks. All timestamps are ISO-8601 UTC.

---

## 1. Public Portal & Intake (`/api/v1/public`, `/api/v1/intake`, `/api/v1/tracking`)

| Method | Endpoint | Auth / Role | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/public/portal-meta` | Public | Active organization info, supported locales (`uz`, `ru`, `en`), public categories & selectable departments. |
| `GET` | `/api/v1/public/content` | Public | News, prevention guides, normative documents, FAQ (localized). |
| `GET` | `/api/v1/public/stats` | Public | Verified, aggregated public statistics with anti-re-identification suppression. |
| `GET` | `/api/v1/public/reports` | Public | Published anonymized transparency reports (`public_reports`). |
| `POST` | `/api/v1/intake/anonymous` | Public (Rate-limited) | Submit anonymous complaint (no session link). Returns `public_number` + one-time `tracking_secret`. |
| `POST` | `/api/v1/intake/identified` | `student`, `employee` | Submit identified complaint; stores PII in `complaint_identity_vault`. |
| `POST` | `/api/v1/tracking/verify` | Public (Rate-limited + lockout) | Verify `(public_number, tracking_secret)` -> returns safe status & applicant-visible messages only. |
| `POST` | `/api/v1/tracking/messages` | Public (Tracking token) | Anonymous applicant sends requested additional info to assigned case. |

---

## 2. Authentication & Personal Cabinet (`/api/v1/auth`, `/api/v1/me`)

| Method | Endpoint | Auth / Role | Purpose |
|---|---|---|---|
| `POST` | `/api/v1/auth/login` | Public (Rate-limited) | Authenticate with email + password (returns MFA challenge if privileged role). |
| `POST` | `/api/v1/auth/mfa/verify` | Pending MFA | Verify TOTP code and establish secure `HttpOnly` session. |
| `POST` | `/api/v1/auth/logout` | Authenticated | Invalidate server session and audit logout. |
| `GET` | `/api/v1/me` | Authenticated | Current user profile, roles, and effective permission codes. |
| `GET` | `/api/v1/me/complaints` | `student`, `employee` | List only caller's own identified complaints. |
| `GET` | `/api/v1/me/complaints/{id}` | `student`, `employee` | Safe detail & applicant-visible messages for caller's own complaint (IDOR-checked). |
| `POST` | `/api/v1/me/complaints/{id}/messages` | `student`, `employee` | Reply to information request on own complaint. |
| `GET` | `/api/v1/me/notifications` | Authenticated | In-app notifications (redacted titles only, no complaint content). |

---

## 3. Case Management & Attachments (`/api/v1/cases`, `/api/v1/attachments`)

| Method | Endpoint | Auth / Role | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/cases` | `anticorruption_unit`, `caseworker` | Triage queue (unit) or assigned-only queue (caseworker), with status/date/category filters. |
| `GET` | `/api/v1/cases/{id}` | `anticorruption_unit`, assigned `caseworker` | Full case detail (excludes identity vault unless separately authorized & audited). |
| `GET` | `/api/v1/cases/{id}/identity` | `anticorruption_unit` (audited) | Read decrypted identity vault for identified case; writes mandatory `audit_logs` entry. |
| `POST` | `/api/v1/cases/{id}/assign` | `anticorruption_unit` | Assign/transfer case with mandatory `coi_checked` attestation and `justification`. |
| `POST` | `/api/v1/cases/{id}/status` | `anticorruption_unit`, assigned `caseworker` | Transition status along valid lifecycle graph with required `reason`; appends `complaint_status_history`. |
| `POST` | `/api/v1/cases/{id}/notes` | `anticorruption_unit`, assigned `caseworker` | Add internal staff note (never exposed to applicant). |
| `POST` | `/api/v1/cases/{id}/messages` | `anticorruption_unit`, assigned `caseworker` | Send safe message / info request to applicant. |
| `POST` | `/api/v1/cases/{id}/attachments` | Intake / Authorized staff | Upload validated attachment (magic-byte + size + scan queue). |
| `GET` | `/api/v1/attachments/{id}/download` | Authorized (object-checked) | Stream `clean` attachment with `Content-Disposition: attachment` and audit log. |

---

## 4. Risk Register, Action Plans & Analytics (`/api/v1/risks`, `/api/v1/action-plans`, `/api/v1/analytics`)

| Method | Endpoint | Auth / Role | Purpose |
|---|---|---|---|
| `GET` / `POST` | `/api/v1/risks` | `anticorruption_unit` (RW), `management`/`auditor` (R) | List and create corruption risk register entries. |
| `POST` | `/api/v1/risks/{id}/assessments` | `anticorruption_unit` | Record inherent/residual probability & impact assessment with history. |
| `GET` / `POST` | `/api/v1/action-plans` | `anticorruption_unit` (RW), `management` (R) | Create & track preventive action plans and measures. |
| `PATCH` | `/api/v1/action-plans/measures/{id}` | `anticorruption_unit`, assigned owner | Update execution status, comments, and evidence attachment. |
| `GET` | `/api/v1/analytics/overview` | `anticorruption_unit`, `management` | Aggregated KPIs: volumes, mean processing time, overdue %, trends, risk/plan summary. |
| `POST` | `/api/v1/public-reports` | `anticorruption_unit` | Generate & publish verified anonymized public report. |

---

## 5. System Administration & Audit (`/api/v1/admin`, `/api/v1/audit`)

| Method | Endpoint | Auth / Role | Purpose |
|---|---|---|---|
| `GET` / `POST` / `PATCH` | `/api/v1/admin/users` | `admin` | Manage user accounts and status (no access to case contents). |
| `PUT` | `/api/v1/admin/users/{id}/roles` | `admin` (MFA required) | Assign/revoke roles & department scopes; logs `CRITICAL` security event. |
| `GET` / `POST` / `PATCH` | `/api/v1/admin/departments` | `admin` | Manage hierarchical university/faculty/department tree. |
| `GET` / `POST` / `PATCH` | `/api/v1/admin/categories` | `admin` | Manage complaint categories and default SLAs. |
| `GET` / `PATCH` | `/api/v1/admin/settings` | `admin` | Manage system settings, languages, and public content blocks. |
| `GET` | `/api/v1/audit/logs` | `auditor` | Query immutable `audit_logs` and `security_events` with filters. |
| `GET` | `/api/v1/audit/verify-chain` | `auditor` | Verify cryptographic hash-chain integrity of `audit_logs`. |
| `GET` | `/api/v1/audit/export` | `auditor` | Audited CSV/JSON export of security & access logs. |
