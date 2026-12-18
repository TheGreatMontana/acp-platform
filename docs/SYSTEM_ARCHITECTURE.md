# UACP — System Architecture

## 1. Architectural Style
**Modular Monolith** (per Section 8 of the UACP Technical Specification). Microservices are explicitly avoided until measurable scale justifies them.

The platform separates concerns into clean internal domain modules inside a single FastAPI backend, paired with a typed React Single-Page Application (SPA) served behind a TLS-terminating reverse proxy.

```mermaid
flowchart LR
    U["Users (Guest, Student, Staff, Caseworker, Management, Admin, Auditor)"]
    RP["Reverse Proxy (Nginx / Caddy - TLS/HTTPS, Security Headers, Rate Limit)"]
    FE["Frontend SPA (React + TypeScript + Vite + Tailwind CSS)"]
    BE["Backend Modular Monolith (Python + FastAPI + Pydantic v2 + SQLAlchemy 2)"]
    PG[("PostgreSQL (Primary DB + Multi-Tenant Isolation)")]
    OBJ[("Object Storage (Local Non-Webroot / S3-Compatible Encrypted Files)")]
    AV["File Scanner (ClamAV / Validation Pipeline)"]
    RD[("Redis (Optional: Rate Limit, Sessions, Background Queue)")]

    U --> RP
    RP --> FE
    RP --> BE
    BE --> PG
    BE --> OBJ
    BE --> AV
    BE -. optional .-> RD
```

---

## 2. Recommended Target Stack & Migration Justification

| Layer | Existing Workspace | Target UACP Stack | Justification |
|---|---|---|---|
| **Backend** | Python 3.11 + FastAPI (`ai_anticorrupt_v2`) | **Python 3.11+ + FastAPI + Pydantic v2 + SQLAlchemy 2 + Alembic** | Preserves existing Python/FastAPI expertise while adding ORM, strict schema validation, and versioned migrations. |
| **Database** | SQLite (`data_v3.db`) | **PostgreSQL 16** | Required by ТЗ Section 7–8 for transactional integrity, row-level isolation, UUID/JSONB, concurrent writes, and production backups. |
| **Frontend** | Jinja2 (`ai_anticorrupt_v2`) & React+JS (`unishield-ai`) | **React + TypeScript + Vite + Tailwind CSS** | Matches ТЗ Section 8; TypeScript eliminates contract drift across 12+ role-scoped workspaces and trilingual i18n. |
| **Storage** | None | **Non-webroot Object Storage (S3/MinIO or isolated filesystem)** | Required by Section 8 & 10 for safe attachment isolation, hash verification, and signed/authenticated downloads. |
| **Testing** | None | **Pytest + httpx (Backend); Vitest + Playwright (Frontend/E2E)** | Required by Section 8 & 13 for automated RBAC, anonymity, IDOR, and lifecycle verification. |
| **Legacy ML / Bot** | Scikit-learn + Aiogram 3 (`ai_anticorrupt_v2`) | **Quarantined / Optional Plugin (disabled by default)** | Telegram bot requires provider & legal approval (ТЗ Section 3.8 & 14); ML classifier must never make binding legal/guilt decisions. |

*Note: No existing folder (`ai_anticorrupt_v2/` or `unishield-ai/`) will be deleted or migrated until the user explicitly approves the repository layout and transition plan.*

---

## 3. Backend Modular Monolith Structure (Proposed)

```text
backend/
  alembic/                     # Database migrations
  app/
    core/                      # Config, logging (PII-redacted), crypto, security headers, rate limits
    db/                        # SQLAlchemy engine, session, base mixins (UTC, tenant_id)
    modules/
      auth/                    # Login, secure sessions, MFA (TOTP), password hashing (Argon2id)
      rbac/                    # Roles, atomic permissions, server-side policy/object guards
      organizations/           # Multi-tenant registry + hierarchical departments
      public_portal/           # Public news, normative docs, FAQ, verified public reports
      intake/                  # Anonymous & identified intake, tracking credential hashing, validation
      cases/                   # Triage, COI checks, assignments, status transitions, notes, messages
      attachments/             # Magic-byte validation, AV scan, hash, non-webroot storage, gated download
      risks/                   # Risk register, assessments, residual risk history
      action_plans/            # Preventive measures, tasks, evidence, overdue tracking
      analytics/               # Aggregated metrics with anti-re-identification suppression
      notifications/           # In-app notification store (redacted payload only)
      audit/                   # Tamper-evident audit_logs & security_events + Auditor export
    main.py                    # FastAPI app assembly & OpenAPI registration
  tests/                       # Pytest suite (auth, RBAC, IDOR, anonymity, files, lifecycle, audit)
```

---

## 4. Multi-Tenancy Isolation Design
- Every tenant-owned table carries a non-null `organization_id` foreign key (`organizations.id`).
- First deployment seeds `Bukhara State University (BuxDU)` as the default active organization.
- All authenticated queries are scoped to the caller's `organization_id` inside repository/service layers (deny cross-tenant access at the data-access boundary).
- Public portal endpoints resolve `organization_id` via configured hostname/slug (defaulting to BuxDU in v1).

---

## 5. Key Architectural Boundaries
1. **Identity Isolation Boundary:** Identified complainant identity records are stored in `complaint_identity_vault` (encrypted at rest, separate permission `complaints.view_identity`, audited on every read). Anonymous complaints have **zero** rows in `complaint_identity_vault` and **zero** foreign keys to `users`.
2. **Administrator Confidentiality Boundary:** System Administrators (`admin` role) manage users, roles, departments, categories, and settings, but are **denied** `cases.read_content` and `complaints.view_identity` by default.
3. **Audit Integrity Boundary:** `audit_logs` and `security_events` are append-only at the application layer (no `UPDATE`/`DELETE` endpoints or repository methods) and protected via sequential SHA-256 hash chaining (`prev_hash` -> `entry_hash`) verifiable by the System Auditor.
