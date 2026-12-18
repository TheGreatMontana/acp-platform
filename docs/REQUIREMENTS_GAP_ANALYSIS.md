# UACP — Requirements Gap Analysis

Every requirement from the 13-page UACP Technical Specification is mapped against the current workspace (`ai_anticorrupt_v2/` + `unishield-ai/`).

**Legend:**
- **Existing:** Implemented and meets the baseline requirement.
- **Partial:** Basic prototype exists, but lacks required security, workflow, data model, or UX depth.
- **Missing:** Not implemented in the repository.
- **Needs Decision:** Requires explicit university / legal / architectural approval before implementation.

---

## 1. Core Vision & Non-Goals (Section 1)

| Requirement | Status | Current Repository State / Gap |
|---|---|---|
| Multi-tenant ready architecture (BuxDU v1, future universities isolated) | **Missing** | No `organizations`/`tenants` isolation layer or `organization_id` scoping in DB or API. |
| Single digital channel for anonymous & identified complaints | **Partial** | Anonymous web form exists (`ai_anticorrupt_v2`); no identified submission or user cabinet. |
| No automatic guilt determination or public accusation ratings | **Partial** | `ai_anticorrupt_v2` does not declare guilt, but `unishield-ai` demo shows faculty risk bars that must never be exposed publicly without anonymization thresholds. |
| Honest anonymity disclosure (do not promise absolute anonymity if infra logs IP) | **Partial** | `portal.html` currently claims *"100% Anonim"* and *"IP-manzilingiz saqlanmaydi"* without infrastructure/proxy disclosure or lawyer-approved wording. **Needs Decision** on legal text. |

## 2. Users, Roles & RBAC (Section 2)

| Role / Capability | Status | Current Repository State / Gap |
|---|---|---|
| Server-side RBAC (deny-by-default, object-level, department-scoped) | **Missing** | `ai_anticorrupt_v2` trusts spoofable `X-Admin-Role` header; no `users`, `roles`, `permissions`, `user_roles`, or object-level checks. |
| Guest / Citizen | **Partial** | Can submit anonymous report and check code; missing public info/news/normative docs/aggregated stats/i18n. |
| Student & Employee/Faculty (authenticated cabinet) | **Missing** | No login, profile, personal complaint list, or secure messaging. |
| Responsible Caseworker (`Ответственный исполнитель`) | **Missing** | No case assignment, conflict-of-interest check, or assigned-only visibility isolation. |
| Anti-Corruption Department (`Антикоррупционное подразделение`) | **Partial** | Basic inbox & status update exist; missing triage queue, assignments, deadlines, escalations, risk register, action plans. |
| Management (`Руководство`) | **Missing** | No dedicated aggregated executive dashboard with restricted case-detail access. |
| System Administrator (`Администратор`) | **Missing** | Current `superadmin` has direct access to complaint contents — **violates Section 2 & 13** (*Admin must NOT automatically access confidential case contents*). |
| System Auditor (`Системный аудитор`) | **Partial** | Read-only role exists in demo, but lacks dedicated tamper-resistant security event audit, access logs (views/downloads), and export controls. |

## 3. Functional Modules (Section 3)

| Module | Status | Gap Summary |
|---|---|---|
| 3.1 Public Portal (Home, About, News, Normative Docs, Public Stats, FAQ, 3 languages: `uz-Latn`, `ru`, `en`) | **Missing** | Only a minimal Uzbek-only form exists (`portal.html`). No CMS/public pages, no public anonymized stats, no trilingual i18n. |
| 3.2 Complaint Intake (Anonymous + Identified, Confidential mode, Date/Period, Attachments, Spam/Rate-limit, Lawyer-approved consent) | **Partial** | Basic text + faculty form exists. Missing identified mode, attachments & AV/type validation, rate limiting, lawyer-approved consent text, and cryptographic one-time tracking credential. **Needs Decision** on confidential mode & categories. |
| 3.3 Complaint Tracking (Unique number + secret credential, safe statuses only) | **Partial** | Plaintext 6-digit code lookup exists (`GET /api/status/{code}`), but secret is stored in plaintext and not paired with a separate public case number. |
| 3.4 Case Management (Triage, COI check, Assignment history, Internal notes vs Applicant messages, Deadlines/Escalation, Formal closure) | **Missing** | Only flat 3-status dropdown (`Yangi/Tekshiruvda/Hal qilindi`) and 1 reply text field exist. |
| 3.5 Risk Management (Risk register, probability/impact scoring, controls, residual risk, history) | **Missing** | Not implemented. **Needs Decision** on university-approved risk scoring methodology. |
| 3.6 Anti-Corruption Action Plans (Tasks, deadlines, owners, evidence docs, reminders, executive report) | **Missing** | Not implemented. |
| 3.7 Analytics & Monitoring (Real API metrics, processing time, overdue %, re-identification protection) | **Partial** | Basic category/faculty counts exist; missing time-series, SLA/overdue tracking, minimum aggregation thresholds (`k-anonymity`), and role-scoped filters. |
| 3.8 Notifications (In-app; external email/SMS/messenger only after provider approval; no sensitive content) | **Partial** | `main.py` sends Telegram message with category & faculty if `BOT_TOKEN` set. Missing in-app notification center & provider approval. **Needs Decision**. |
| 3.9 System Administration (Users, roles, permissions, departments, categories, SLAs, languages, backups) | **Missing** | Not implemented. |
| 3.10 Audit & Security (Logins, case views, file downloads, status/assignment/role changes, tamper resistance, no secrets in logs) | **Partial** | Only login, status update, export, and blocked delete are logged in SQLite. Missing view/download/permission-change logs, tamper-evident hash chaining, and log-redaction middleware. |

## 4. Database, Architecture, Security & QA (Sections 7–13)

| Area | Status | Gap Summary |
|---|---|---|
| PostgreSQL + SQLAlchemy + Alembic + 17 target tables | **Missing** | Currently 2 SQLite tables (`complaints`, `audit_logs`), no migrations, no identity vault, no UTC normalization. |
| React + TypeScript + Vite + Tailwind CSS (Modern Institutional UI) | **Partial** | `unishield-ai/` uses React + Vite + Tailwind but JS-only and disconnected from backend. |
| Security (HTTPS, MFA for privileged roles, Argon2/bcrypt, CSRF/XSS/SQLi, IDOR protection, encrypted sensitive fields) | **Missing** | Hardcoded password `"123"`, spoofable `X-Admin-Role`, exposed `BOT_TOKEN` in repo, no CSRF/rate-limit/MFA. |
| Automated Tests (Pytest backend + frontend/E2E) | **Missing** | Zero test files exist in the repository. |
| Legal & Institutional Sign-offs (Section 14) | **Needs Decision** | All 8 items in Section 14 require BuxDU administration & legal counsel confirmation prior to pilot launch. |
