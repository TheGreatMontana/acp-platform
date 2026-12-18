# UACP — Open Questions & Decisions Requiring Approval

Per the UACP Technical Specification (Section 14 & Non-Negotiable Rule #1), the agent **must not invent business rules, legal formulas, or institutional policies**. Below are all open decisions, each paired with a **safe proposed default** for development until Bukhara State University (BuxDU) leadership and legal counsel provide formal sign-off.

---

## 1. Repository & Architecture Decisions (User Approval Needed Before Phase 2)

| # | Question | Safe Proposed Default |
|---|---|---|
| **Q1** | How should we handle the two existing prototype folders (`ai_anticorrupt_v2/` and `unishield-ai/`) and root `.pptx`/`.zip` files? | Keep them untouched in an `archive/` (or leave untouched in place) and build the clean UACP modular monolith in new `backend/` (Python/FastAPI/PostgreSQL) and `frontend/` (React/TypeScript/Vite/Tailwind) directories. |
| **Q2** | Should the existing Scikit-learn NLP classifier and Aiogram 3 Telegram bot from `ai_anticorrupt_v2/` be included in UACP v1 or deferred? | **Defer** both from core UACP v1 (per ТЗ Section 3.8 & 1.2: external messengers require provider approval and AI must never make binding decisions). Keep code preserved for optional future plugin if approved. |
| **Q3** | Confirm immediate revocation of the exposed Telegram `BOT_TOKEN` found in `ai_anticorrupt_v2/.env.example` and `docker-compose.yml`? | Revoke via `@BotFather` immediately and never commit real tokens or `.env` files to Git. |
| **Q4** | Confirm migration from SQLite -> PostgreSQL 16 + Alembic and JS -> TypeScript for the frontend? | **Yes (Recommended per ТЗ Section 8):** PostgreSQL 16 + SQLAlchemy 2 + Alembic for backend; React + TypeScript + Vite + Tailwind CSS for frontend. |

---

## 2. Institutional & Legal Decisions Required Before Pilot Launch (ТЗ Section 14)

| # | Decision Required from BuxDU / Legal Counsel | Safe Proposed Default (Dev / Synthetic Mode Only) |
|---|---|---|
| **L1** | **Legal model of Anonymous vs Confidential vs Identified complaints:** Confirm whether `"confidential"` mode is legally distinct from `"identified"` under Uzbekistan law and university bylaws. | Implement `anonymous` and `identified` first; keep `confidential` behind a feature flag until legal definition is signed off. |
| **L2** | **Lawyer-approved consent & false-allegation notice wording** (in Uzbek Latin, Russian, and English) referencing applicable Uzbekistan laws. | Display clearly labeled `[LEGAL REVIEW PENDING — DRAFT NOTICE]` placeholder in dev/staging; block production launch until lawyer-approved text is supplied. |
| **L3** | **Responsible units, routing rules, SLA deadlines, and escalation chain:** Who triages, how many days per stage, and who receives overdue escalations? | Default configurable SLA: Initial triage = `2 business days`, Investigation = `15 calendar days`, Escalation to Anti-Corruption Unit Head at `80%` and `100%` of SLA (all editable in `system_settings`). |
| **L4** | **University SSO / Account Integration:** Will UACP integrate with BuxDU's existing HEMIS / LDAP / SSO accounts, or use standalone UACP accounts for v1? | Standalone UACP accounts with email + Argon2id password + TOTP MFA for privileged roles in v1, with an OIDC/SSO adapter interface ready for future integration. |
| **L5** | **Approved complaint categories & selectable departments** for the public intake form. | Configurable dictionaries in `complaint_categories` and `departments`; seed synthetic BuxDU faculties and 4 core categories (Bribery/Extortion, Pressure/Retaliation, Unfair Assessment/COI, Unauthorized Collections) for dev only. |
| **L6** | **Notification channels & approved providers:** Which external email/SMS/messenger providers are approved by BuxDU? | **In-app notifications only** by default; external adapters disabled until provider approval. Never include complaint text or PII in any notification. |
| **L7** | **Corruption Risk Assessment Methodology:** Confirm the exact probability/impact scale (e.g., 1–5 matrix) and thresholds approved by BuxDU. | Configurable `1–5` Probability x `1–5` Impact matrix (`Low 1–5`, `Medium 6–12`, `High 15–25`) with versioned `methodology_version` field. |
| **L8** | **Public Statistics Scope & Re-Identification Threshold:** Which metrics are public and what minimum cell count (`k`) prevents re-identification? | Publish only organization-wide totals by period, category, and status; suppress any department/category breakdown cell with `< 5` cases (`k = 5`). |
| **L9** | **Hosting, Data Localization, Retention, Backups & Incident Response:** Confirm server location in Uzbekistan (per Law on Personal Data), retention periods, RPO/RTO targets, and backup encryption ownership. | Design for on-premise / Uzbekistan-hosted Linux + Docker deployment; automated daily encrypted `pg_dump` backups; configurable retention policy (`retention_until`). |
| **L10** | **Management Case-Detail Access & Caseworker Identity Access:** Confirm exact policy for opt-in permissions (`cases.read_internal_notes` for Management, `complaints.view_identity` for Caseworkers). | **Deny by default** for both; enable only via explicit role-permission grant with mandatory per-view audit logging. |
