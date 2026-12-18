# UACP — Complete Page Inventory

Every screen below specifies **Route, Purpose, Allowed Roles, Displayed Data, Actions, Validation, UI States (Loading/Empty/Error/Success), and Server Permissions**. No decorative or non-functional controls are permitted.

---

## 1. Public Portal Screens

| ID | Route | Screen | Allowed Roles | Data Displayed | Primary Actions & Validation | States & Permissions |
|---|---|---|---|---|---|---|
| **P-01** | `/` | Public Home | All (`guest`+) | Institutional overview, how UACP works, anonymity boundaries, latest 3 public news/reports, quick entry cards. | Navigate to `/submit`, `/track`, `/statistics`, `/about`; switch language. | Loading skeletons; Error banner on API fail; `public.read`. |
| **P-02** | `/about` | About, Rules & FAQ | All | Modes (`anonymous` vs `identified`; `confidential` hidden while feature-flagged off), privacy/anonymity limits, FAQ accordion. | Expand FAQ; navigate to `/submit`. | Empty state if CMS has no FAQ; `public.read`. |
| **P-03** | `/documents` | News & Normative Docs | All | Published university anti-corruption news and official normative documents (PDF links). | Filter by type/search; download public normative docs. | Empty state ("No documents published yet"); `public.read`. |
| **P-04** | `/statistics` | Public Anonymized Statistics | All | Org-wide totals by period/category/status; published `public_reports`; cells `< 5` (`k=5` `DEV_DEFAULT`) explicitly suppressed (`< 5 / Hidden for privacy`). | Filter by period; view published report summary. | Empty state when period has insufficient volume; `public.read`. |
| **P-05** | `/submit` | Complaint Intake Form | All (`anonymous`), Auth (`identified`) | Mode selector (`Anonymous` / `Identified`), `[LEGAL REVIEW PENDING — DRAFT NOTICE]` consent banner, category, optional department, description, event period, optional attachments (allowed MIME/size hints). | Validate min/max length, required category, consent checkbox, file type/size; submit (`POST /api/v1/intake/*`). | Loading spinner on submit; inline field errors; rate-limit 429 error; **Success screen displays `public_number` + one-time `tracking_secret` with mandatory copy/save warning** (never shown again). |
| **P-06** | `/track` | Anonymous Case Tracker | All | Input form for `public_number` + `tracking_secret` (masked input). After verify: safe status badge, timeline of safe statuses, applicant-visible messages, info-request reply form. | Submit credentials (`POST /api/v1/tracking/verify`); send reply if status is `awaiting_info`. | Invalid credential error + lockout notice after repeated fails; empty messages state; never shows internal notes or staff PII. |

---

## 2. Authentication & Personal Cabinet Screens

| ID | Route | Screen | Allowed Roles | Data Displayed | Primary Actions & Validation | States & Permissions |
|---|---|---|---|---|---|---|
| **A-01** | `/login` | Sign In & MFA | Unauthenticated | Email + password form; step-2 TOTP 6-digit MFA code input for privileged roles. | Validate email/password; verify MFA; redirect to role default workspace. | Inline auth error (generic message, no account enumeration); lockout error on 429. |
| **C-01** | `/app/cabinet` | My Complaints | `student`, `employee` (and staff for own cases) | Table of caller's own identified complaints (`public_number`, category, safe status, updated date). | Filter by status; open `/app/cabinet/complaints/:id`; button to submit new identified complaint. | Loading skeleton; Empty state ("You have no identified submissions"); `cases.read_own`. |
| **C-02** | `/app/cabinet/complaints/:id` | My Complaint Detail | Owner only | Safe status timeline, own submission summary, own attachments, authorized messages from unit. | Reply to info request (`POST /api/v1/me/complaints/:id/messages`). | 403/404 protection against IDOR; never exposes internal notes; `cases.read_own`. |
| **C-03** | `/app/notifications` | In-App Notifications | Authenticated | List of redacted notifications (event title, timestamp, read/unread badge, link to entity). | Mark read / mark all read; navigate to target screen. | Empty state ("No notifications"); zero complaint text or PII displayed. |
| **C-04** | `/app/profile` | Profile & Security | Authenticated | Name, email, department, assigned roles, MFA enrollment status (`Enabled/Setup TOTP`). | Change password (current + new >=12 chars); enroll/verify TOTP MFA. | Validation errors; success toast on password/MFA update. |

---

## 3. Caseworker & Anti-Corruption Unit Screens

| ID | Route | Screen | Allowed Roles | Data Displayed | Primary Actions & Validation | States & Permissions |
|---|---|---|---|---|---|---|
| **W-01** | `/app/unit/triage` | Triage Queue | `anticorruption_unit` | Queue of `new` / `initial_review` cases with SLA countdown (`DEV_DEFAULT` badge), category, mode, department. | Filter/search; open case detail; quick-open Assign modal. | Empty state ("Triage queue is clear"); `cases.triage_and_assign`. |
| **W-02** | `/app/workspace/assigned` | My Assigned Cases | `caseworker`, `anticorruption_unit` | Strictly cases actively assigned to caller (`public_number`, status, SLA due date, overdue flag). | Filter by status/overdue; open `/app/cases/:id`. | Empty state ("No cases currently assigned to you"); `cases.read_assigned`. |
| **W-03** | `/app/cases/:id` | Case Detail & Investigation | `anticorruption_unit`, assigned `caseworker` | Header (number, mode, status, SLA), Description, Attachments (scan status + gated download), **Tab 1: Internal Notes**, **Tab 2: Applicant Messages**, **Tab 3: Status & Assignment History**, **Identity Vault panel (separate audited "Reveal Identity" button for identified cases only)**. | Assign/Transfer (requires COI checkbox + justification); Change Status (valid transitions only + mandatory reason); Add Internal Note; Send Applicant Message; Download clean attachment. | 403 if unassigned caseworker; attachment disabled while `pending`/`quarantined`; confirmation dialog for formal closure; every sensitive view audited. |
| **W-04** | `/app/unit/risks` | Risk Register & Assessments | `anticorruption_unit` (RW), `management` / `auditor` (R) | Filterable table of processes & corruption risks, inherent score, residual score, level (`Low 1–5`, `Medium 6–12`, `High 13–25` `DEV_DEFAULT`), owner, status. | Create/edit risk; log new inherent/residual assessment with rationale (`methodology_version` recorded). | Empty state; validation on 1–5 integer bounds; `risks.manage` / `risks.read`. |
| **W-05** | `/app/unit/action-plans` | Preventive Action Plans | `anticorruption_unit` (RW), `management` (R), owners (update) | Plans & tasks with responsible owner, deadline, overdue indicator, completion status, evidence doc link. | Create plan/measure; update progress + upload evidence; export executive summary. | Empty state; overdue highlight; `action_plans.manage`. |

---

## 4. Management, System Admin & Audit Screens

| ID | Route | Screen | Allowed Roles | Data Displayed | Primary Actions & Validation | States & Permissions |
|---|---|---|---|---|---|---|
| **M-01** | `/app/management` | Management Dashboard | `management`, `anticorruption_unit` | Aggregated KPIs (total, open, mean processing days, overdue %), intake vs closure trend chart, risk level summary, action-plan completion %. **No individual case text or applicant identities.** | Filter by date range / category; view published/draft executive summaries. | Clearly labeled `DEMO / SYNTHETIC` badge in dev; `analytics.read_aggregated`. |
| **AD-01** | `/app/admin/users` | User & Role Management | `admin` | Users table (name, email, department, roles, MFA status, active/disabled). **Zero access to cases.** | Create user, deactivate user, assign/revoke roles (MFA re-check for privileged roles). | Validation errors; audit confirmation toast; `system.manage_users_roles`. |
| **AD-02** | `/app/admin/dictionaries` | Departments, Categories & SLAs | `admin` | Hierarchical department tree, complaint categories (`uz/ru/en`), configurable SLA days (`DEV_DEFAULT` tag), risk thresholds. | Add/edit/toggle active state for departments & categories; update SLA settings. | Prevent deleting referenced dictionaries (deactivate only); `system.manage_dictionaries`. |
| **AD-03** | `/app/admin/content` | Public Content & Settings | `admin` | Editable legal notice drafts (`uz/ru/en`), news/normative docs CMS, public stats `k`-threshold, retention/backup settings. | Edit & publish public materials; toggle feature flags (e.g., `confidential` mode remains off). | Warning banner if legal notice still marked `DRAFT`; `system.manage_dictionaries`. |
| **AU-01** | `/app/audit` | Audit Logs & Security Events | `auditor` | Immutable table of `audit_logs` & `security_events` (timestamp UTC, actor, role, action, object, outcome, chain status). | Filter by date/actor/action/outcome; run **"Verify Hash Chain"** (`GET /api/v1/audit/verify-chain`); export CSV/JSON (audited). | Chain valid (emerald) vs tampered (crimson) banner; strictly read-only; `audit.read_and_export`. |
