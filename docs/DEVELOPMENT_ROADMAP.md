# UACP — Phased Development Roadmap

Aligned with **Section 12 (План реализации)** and **Section 15–16 (Последовательные этапы PROMPT 01–05)** of the UACP Technical Specification. No phase proceeds without explicit review and approval of the previous phase's exit gate.

---

## Phase 0 — Discovery & Repository Audit (`PROMPT 01` — CURRENT)
- **Deliverables:** 10 baseline engineering & gap-analysis documents in `docs/`.
- **Actions:** Full inspection of `ai_anticorrupt_v2/` and `unishield-ai/`; secret-exposure and security-gap identification; open questions requiring BuxDU / legal sign-off.
- **Exit Gate:** Stakeholder approves architecture, target stack, repository organization plan, and answers/accepts defaults in `docs/OPEN_QUESTIONS.md`.

## Phase 1 — UX/UI & Design System (`PROMPT 02`)
- **Deliverables:** `docs/INFORMATION_ARCHITECTURE.md`, `docs/PAGE_INVENTORY.md`, `docs/DESIGN_SYSTEM.md`, `docs/USER_FLOWS.md`, `docs/COMPONENT_LIBRARY.md`.
- **Scope:** Modern Institutional / Digital Governance design system (light theme, navy primary, restrained teal/emerald accent, Inter typography, `uz-Latn` / `ru` / `en` localization specs) covering all 7 portal/workspace areas and every loading/empty/error/success state.
- **Exit Gate:** Approved page inventory, component contracts, and key user flows.

## Phase 2 — Foundation & Infrastructure Setup
- **Scope:** Initialize Git repository (after revoking exposed Telegram token and purging secrets), establish clean `backend/` and `frontend/` directories (preserving legacy folders or archiving per approval), PostgreSQL + Alembic baseline migrations, Docker Compose (working dev/prod config), structured PII-redacted logging, CI test runner.
- **Exit Gate:** Reproducible local startup (`docker compose up` / `uvicorn` + `vite`) and passing smoke tests.

## Phase 3 — Backend & Database Implementation (`PROMPT 03`)
Implemented in small, reviewable, tested increments:
1. Core schema migrations, multi-tenant root (`BuxDU` seed), constraints, UTC mixins.
2. Auth (Argon2id, secure sessions, TOTP MFA for privileged roles) & deny-by-default RBAC + object-level guards.
3. Departments, users, categories, and system settings (Admin module isolated from case content).
4. Anonymous intake (one-time hashed tracking credential, rate limits) + Identified intake (`complaint_identity_vault`).
5. Tracking verification & secure two-way applicant messaging.
6. Case lifecycle workflow (triage, COI check, assignments, status history, internal notes, SLA/overdue tracking).
7. Secure attachments (magic-byte/size validation, AV scan gate, non-webroot storage, audited download).
8. Risk register, risk assessments, preventive action plans, and in-app notifications.
9. Aggregated analytics (anti-re-identification suppression), public portal content/reports, and tamper-evident Audit-Log + chain verifier.
- **Exit Gate:** Full Pytest suite passing (auth, RBAC, IDOR, anonymity, isolation, lifecycle, files, audit) + OpenAPI verified.

## Phase 4 — Frontend & API Integration (`PROMPT 04`)
- **Scope:** React + TypeScript + Vite + Tailwind CSS application with typed API client, role-aware navigation, trilingual i18n (`uz`, `ru`, `en`), and all approved screens connected to live `/api/v1` endpoints (zero mock data in production paths, zero decorative non-working controls).
- **Exit Gate:** End-to-end browser verification across all roles and languages; component + E2E tests passing.

## Phase 5 — Security Audit, QA & Release Readiness (`PROMPT 05`)
- **Deliverables:** `docs/QA_TEST_REPORT.md`, `docs/SECURITY_AUDIT.md`, `docs/PRIVACY_REVIEW.md`, `docs/BUG_REPORT.md`, `docs/RELEASE_CHECKLIST.md`.
- **Scope:** OWASP ASVS / Top 10 testing (auth/MFA, IDOR, anonymity, file upload security, XSS/CSRF/SQLi, rate limiting, public re-identification checks, backup/restore drill).
- **Exit Gate:** Zero open Critical/High defects without accepted mitigation plan; legal & institutional sign-offs completed for BuxDU pilot launch.
