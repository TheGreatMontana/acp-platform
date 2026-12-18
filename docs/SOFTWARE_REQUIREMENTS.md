# UACP — Software Requirements Specification (SRS)

## 1. Scope & Purpose
UACP (University Anti-Corruption Platform) is a modular web platform for **Bukhara State University (BuxDU)** to prevent corruption risks, receive and manage anonymous and identified complaints safely, track risk registers and preventive action plans, provide aggregated analytics to leadership, and publish anonymized public transparency reports.

All functional requirements are traced directly to Sections 1–13 of the UACP Technical Specification. Items marked `[NEEDS DECISION]` must not be finalized in production logic until approved by the university / legal team.

---

## 2. Functional Requirements

### FR-01: Public Portal
- **FR-01.1:** Publicly accessible institutional landing page describing UACP, its scope, and legal boundaries.
- **FR-01.2:** Anti-corruption prevention information, news, normative documents, and FAQ/rules explaining complaint types, confidentiality, and technical limits of anonymity.
- **FR-01.3:** Public anonymized statistics and verified public reports (`public_reports`), strictly enforcing re-identification thresholds `[NEEDS DECISION: minimum aggregation threshold]`.
- **FR-01.4:** Full UI language switching across **Uzbek (Latin)**, **Russian**, and **English** on all key public and internal flows.

### FR-02: Complaint Intake
- **FR-02.1:** Allow **Anonymous** submission without registration, name, phone, or email, and without linking to any active authenticated session.
- **FR-02.2:** Allow **Identified** submission for authenticated students/employees (or approved identity verification `[NEEDS DECISION]`), storing identity attributes strictly in `complaint_identity_vault` separated from case content.
- **FR-02.3:** Support **Confidential** mode only after legal & technical definition `[NEEDS DECISION]`.
- **FR-02.4:** Intake fields: category (from approved dictionary), department (optional), description, event date/period (optional), file attachments (optional), and preferred secure communication channel (identified only).
- **FR-02.5:** Mandatory consent/notice of data processing rules and false-allegation legal warning using **lawyer-approved wording** `[NEEDS DECISION]`.
- **FR-02.6:** Server-side validation, rate limiting, anti-spam protection, and secure file validation (MIME/magic bytes, size limits, malware scan, non-webroot storage).
- **FR-02.7:** On anonymous submission, generate a non-sequential public case reference + cryptographically strong secret tracking credential. Display the secret **exactly once**; store only its cryptographic hash (`anonymous_tracking_credentials`).

### FR-03: Complaint Tracking
- **FR-03.1:** Anonymous applicants check status using `(case_number, tracking_secret)` verified via constant-time hash comparison.
- **FR-03.2:** Identified applicants view their own complaints, safe statuses, and authorized messages inside their personal cabinet.
- **FR-03.3:** Never expose internal notes, staff personal data, investigation files, or restricted documents to applicants.

### FR-04: Case Management & Lifecycle
- **FR-04.1:** Triage queue for new complaints (completeness and jurisdiction check).
- **FR-04.2:** Mandatory conflict-of-interest (COI) check before assigning a caseworker or department; record assignment/transfer justification.
- **FR-04.3:** Strict separation between internal caseworker notes and applicant-visible messages.
- **FR-04.4:** Ability to request additional information from the applicant via the secure tracking channel / personal cabinet.
- **FR-04.5:** SLA deadline tracking, reminders, and overdue escalation `[NEEDS DECISION: SLA durations & escalation chain]`.
- **FR-04.6:** Official status workflow:
  `new` -> `initial_review` -> `assigned` -> `in_progress` -> (`awaiting_info` / `referred_external`) -> `decision_made` -> `closed`  
  Additional statuses: `rejected_with_reason`, `duplicate`, `redirected`, `suspended`.
- **FR-04.7:** Every status transition records UTC timestamp, actor, reason, and immutable entry in `complaint_status_history`. No regular user may delete status history.
- **FR-04.8:** A `"confirmed"` outcome is permitted only via a formally authorized decision; a submitted complaint never constitutes proof of wrongdoing.

### FR-05: Risk Management
- **FR-05.1:** Maintain a structured `risk_register` of university processes and corruption risks (category, department/process, description, root cause, potential impact).
- **FR-05.2:** Probability and impact scoring using a university-approved methodology `[NEEDS DECISION]`.
- **FR-05.3:** Control/prevention measures with owner, deadline, execution status, residual risk reassessment, and full scoring history (`risk_assessments`).

### FR-06: Anti-Corruption Action Plans
- **FR-06.1:** Create and track preventive action plans (`action_plans`, `preventive_measures`) with tasks, deadlines, responsible units, supporting documents, comments, overdue alerts, and executive summary reports.

### FR-07: Analytics & Monitoring
- **FR-07.1:** Compute all metrics from live database/API queries (never hardcode production stats; clearly label any development fixtures).
- **FR-07.2:** Metrics: volume by period/category/status, mean processing time, overdue rate, intake vs closure trends, risk & action-plan summaries.
- **FR-07.3:** Department-level breakdowns enforce RBAC and anti-re-identification suppression thresholds.

### FR-08: Notifications
- **FR-08.1:** In-app notifications for assignments, status updates, new messages, and approaching deadlines.
- **FR-08.2:** External channels (email/SMS/messenger) disabled by default until provider selection and university approval `[NEEDS DECISION]`.
- **FR-08.3:** Notifications must **never** include complaint text, applicant identity, evidence, or sensitive details.

### FR-09: System Administration & Audit
- **FR-09.1:** Admin UI for users, roles, permissions, department hierarchy, categories, SLAs, languages, public content, and backup/integration settings (without automatic access to confidential case contents).
- **FR-09.2:** Comprehensive tamper-evident `audit_logs` and `security_events` covering logins, sensitive case views, file downloads, status/assignment/role changes, and exports, with dedicated Auditor review and export.

---

## 3. Non-Functional Requirements
- **NFR-01 Reliability:** Transactional persistence; zero loss of submitted complaints; graceful error handling.
- **NFR-02 Multi-Tenancy:** Every domain table includes `organization_id` (defaulting to BuxDU in v1) with strict query-level isolation.
- **NFR-03 Security:** TLS/HTTPS, MFA for privileged roles, server-side deny-by-default RBAC, IDOR prevention, OWASP Top 10 / ASVS alignment, zero sensitive data in application logs.
- **NFR-04 Usability & Accessibility:** Light institutional theme, responsive desktop/tablet/mobile layouts, clear empty/loading/error/success states, zero non-functional controls.
- **NFR-05 Maintainability & Recovery:** Modular monolith, typed frontend & backend, Alembic migrations, automated Pytest + UI tests, documented RPO/RTO backup and restore testing.
