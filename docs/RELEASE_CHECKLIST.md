# UACP — Release & Pilot Readiness Checklist (PROMPT 05)

**Current Status:** **NOT READY FOR PRODUCTION PILOT** — Development MVP & Security Baseline verified on synthetic data; institutional, legal, and infrastructure gates below remain mandatory before accepting any real reports.

---

## 1. Technical & Security Gates
- [x] Modular monolith backend (`backend/`) with 18+ PostgreSQL-compatible SQLAlchemy 2 models
- [x] Server-side Argon2id auth, revocable sessions, TOTP MFA for privileged roles, deny-by-default RBAC
- [x] Anonymous intake with one-time hashed secret (`anonymous_tracking_credentials`) and lockout
- [x] Identified intake with separated encrypted `complaint_identity_vault` and audited access
- [x] Hash-chained append-only `audit_logs` + `/api/v1/audit/verify-chain`
- [x] Pytest security & functional suite passing (`6/6`, including production fail-fast config, double-submit CSRF, MFA, RBAC, IDOR, COI, attachments, k=5, audit chain)
- [x] React + TypeScript + Vite + Tailwind CSS trilingual frontend (`uz/ru/en`) with full interactive CRUD UI (Cases/COI/Attachments, Risks, Action Plans, Admin Provisioning, Auditor Verify-Chain) built cleanly (`tsc -b && vite build`)
- [x] Production fail-fast validation (`validate_production_config`), double-submit CSRF middleware, HSTS/CSP headers, multi-stage Nginx `Dockerfile`, root `docker-compose.uacp.yml`, Alembic initial migration (`0001_initial_uacp.py`), and encrypted PostgreSQL backup/restore scripts (`deploy/backup_postgres.sh`, `deploy/restore_postgres.sh`)
- [ ] **CRITICAL (Owner Action):** Revoke legacy exposed Telegram `BOT_TOKEN` via `@BotFather` and purge from legacy archive before Git push
- [ ] Execute `docker compose -f docker-compose.uacp.yml up` on Uzbekistan/BuxDU Linux host and run a live PostgreSQL 16 backup/restore drill
- [ ] Connect real ClamAV antivirus daemon for uploaded attachments + EXIF metadata stripping in production
- [ ] Add Redis-backed distributed rate limiting when running multiple Uvicorn workers

## 2. Legal & Institutional Gates (Bukhara State University)
- [ ] Written legal sign-off on `anonymous` / `identified` / `confidential` modes (L1)
- [ ] Lawyer-approved consent & false-allegation notices in `uz`, `ru`, `en` (`UACP_LEGAL_NOTICES_APPROVED=true`) (L2)
- [ ] Official responsible units, routing rules, SLA durations, and escalation chain approved (L3)
- [ ] Official complaint categories and department hierarchy approved (L5)
- [ ] Notification channels and approved providers confirmed (L6)
- [ ] Risk assessment matrix & thresholds (`Low 1–5`, `Medium 6–12`, `High 13–25`) approved (L7)
- [ ] Public statistics indicators & `k`-anonymity threshold approved (L8)
- [ ] Hosting in Uzbekistan, data localization, retention periods, RPO/RTO, and incident response approved (L9)
- [ ] User & administrator training completed and pilot acceptance act signed
