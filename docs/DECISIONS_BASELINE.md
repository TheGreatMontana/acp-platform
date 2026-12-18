# UACP — Approved Decisions & Working Implementation Baseline

**Status:** Working development baseline (approved 2026-12-15).  
**Note:** Institutional, legal, SLA, retention, and privacy-threshold settings remain `DEV_DEFAULT` / `[LEGAL REVIEW PENDING]` until formal written sign-off by Bukhara State University (BuxDU) leadership and legal counsel. Synthetic test data only until pilot sign-off.

## Summary of Recorded Decisions
- **Q1 (Repo Layout):** Preserve `ai_anticorrupt_v2/`, `unishield-ai/`, `.pptx`, `.zip` untouched; build UACP cleanly in new `backend/` and `frontend/` directories.
- **Q2 (Legacy ML & Telegram Bot):** Excluded from UACP v1 core; preserved as optional future modules. AI never determines guilt or takes binding decisions.
- **Q3 (Exposed Token):** Owner action required to revoke live `BOT_TOKEN` via `@BotFather`; never commit secrets or `.env` to Git.
- **Q4 (Target Stack):** Backend `Python + FastAPI + PostgreSQL 16 + SQLAlchemy 2 + Alembic`; Frontend `React + TypeScript + Vite + Tailwind CSS`.
- **L1 (Modes):** Implement `anonymous` and `identified` in v1; keep `confidential` behind a feature flag (`FEATURE_CONFIDENTIAL_MODE=false`). One-time high-entropy secret for anonymous tracking (stored hashed only). Separate `complaint_identity_vault` for identified cases.
- **L2 (Legal Notices):** Editable drafts in `uz-Latn`, `ru`, `en` prefixed with `[LEGAL REVIEW PENDING — DRAFT NOTICE]`; production intake blocked until lawyer-approved text is configured.
- **L3 (SLAs & Routing):** Configurable in DB; `DEV_DEFAULT` values: Triage = 2 business days, Investigation = 15 calendar days, Warning = 80%, Escalation = 100%.
- **L4 (Auth & SSO):** Standalone UACP accounts in v1, Argon2id hashing, mandatory TOTP MFA for privileged roles; OIDC/SSO adapter interface prepared without mocking live HEMIS/LDAP.
- **L5 (Dictionaries):** Editable `complaint_categories` and `departments`; 4 synthetic dev categories (Bribery/Extortion, Pressure/Retaliation, Unfair Assessment/COI, Unauthorized Collections).
- **L6 (Notifications):** In-app only in v1; external channels disabled; zero complaint text, PII, evidence, or secrets inside notifications.
- **L7 (Risk Matrix):** Configurable 1–5 Probability x 1–5 Impact with continuous ranges: `Low: 1–5`, `Medium: 6–12`, `High: 13–25` (fixes 13–14 gap) + `methodology_version`.
- **L8 (Public Stats):** Organization-wide aggregates only by period/category/status; suppress cells `< 5` (`k = 5`, `DEV_DEFAULT`); check cross-filter re-identification risk.
- **L9 (Hosting & Backups):** On-premise / Uzbekistan-hosted Linux + Docker, TLS/HTTPS, daily encrypted PostgreSQL backups, configurable `retention_until`.
- **L10 (Access Separation):** Deny-by-default server-side RBAC; Management sees aggregated analytics only by default; Admin has zero automatic access to confidential case contents; every sensitive view/download audited.
