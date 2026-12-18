# UACP — Database Design (PostgreSQL)

## 1. Comparison with Existing Schema
- **Current `ai_anticorrupt_v2/app/data_v3.db` (SQLite):** Only 2 flat tables (`complaints`, `audit_logs`). Stores plaintext 6-digit `case_code` inside `complaints`, no users/roles/departments tables, no status history, no attachments, no identity vault, no risk/action-plan tables, local string timestamps instead of UTC.
- **Target UACP Schema (PostgreSQL + Alembic):** Normalized relational schema with foreign keys, check constraints, composite indexes, UTC `TIMESTAMPTZ`, non-sequential UUID primary keys, and `organization_id` tenant scoping.

---

## 2. Core Technical Principles (ТЗ Section 7)
1. **Non-Sequential Identifiers:** Primary keys use `UUIDv4` (or `UUIDv7` where ordering is internal-only); public complaint reference numbers use non-sequential random alphanumeric codes (e.g., `UACP-2026-K7M9X2`) so submission volume and order are never leaked.
2. **UTC Timestamps:** All `created_at`, `updated_at`, `due_at`, and `occurred_at` columns use PostgreSQL `TIMESTAMPTZ` stored in UTC.
3. **Strict Separation of Content, Identity, and Files:**
   - Case content lives in `complaints` and `complaint_messages`.
   - Identified complainant PII lives exclusively in `complaint_identity_vault` (encrypted column payload + dedicated access audit).
   - Anonymous tracking secrets live in `anonymous_tracking_credentials` as salted cryptographic hashes (**never plaintext**).
   - Binary files live in isolated object storage outside webroot; only metadata & SHA-256 checksums live in `complaint_attachments`.
4. **Retention & Archival Policy:** Soft-archive fields (`archived_at`, `retention_until`) governed by university-approved legal retention schedules; hard deletion of audit/status history blocked at the application and DB-role layer.

---

## 3. Entity-Relationship Overview

```mermaid
erDiagram
    organizations ||--o{ departments : has
    organizations ||--o{ users : has
    organizations ||--o{ complaints : owns
    organizations ||--o{ risk_register : owns
    organizations ||--o{ action_plans : owns
    organizations ||--o{ public_reports : publishes

    users ||--o{ user_roles : assigned
    roles ||--o{ user_roles : grants
    roles ||--o{ role_permissions : includes
    permissions ||--o{ role_permissions : defines

    complaints ||--o| complaint_identity_vault : "optional (identified only)"
    complaints ||--o| anonymous_tracking_credentials : "optional (anonymous only)"
    complaints ||--o{ complaint_attachments : has
    complaints ||--o{ complaint_status_history : tracks
    complaints ||--o{ complaint_assignments : assigns
    complaints ||--o{ complaint_messages : contains

    risk_register ||--o{ risk_assessments : history
    action_plans ||--o{ preventive_measures : contains
```

---

## 4. Table Definitions (All 17 Target Entities + Multi-Tenant Root)

| Table | Key Columns | Constraints / Security Notes |
|---|---|---|
| `organizations` | `id (UUID PK)`, `slug (UNIQUE)`, `name_uz`, `name_ru`, `name_en`, `is_active`, `created_at` | Multi-tenant root; BuxDU seeded in v1. |
| `departments` | `id (UUID PK)`, `organization_id (FK)`, `parent_id (FK self)`, `code`, `name_uz`, `name_ru`, `name_en`, `is_selectable_in_intake`, `is_active` | Supports University -> Faculty -> Chair/Unit hierarchy. |
| `users` | `id (UUID PK)`, `organization_id (FK)`, `department_id (FK NULL)`, `email (UNIQUE)`, `password_hash`, `full_name`, `phone (NULL)`, `mfa_enabled`, `mfa_secret_enc`, `status`, `created_at` | Argon2id password hash; MFA required for privileged roles. |
| `roles` / `permissions` / `user_roles` / `role_permissions` | `role_id`, `permission_code`, `user_id`, `department_scope_id (NULL)` | Atomic RBAC permissions with optional department scoping. |
| `complaint_categories` | `id (UUID PK)`, `organization_id (FK)`, `code`, `name_uz`, `name_ru`, `name_en`, `default_sla_days`, `default_unit_id (FK NULL)`, `is_active` | University-approved intake categories & routing defaults. |
| `complaints` | `id (UUID PK)`, `organization_id (FK)`, `public_number (UNIQUE)`, `mode (anonymous/identified/confidential)`, `category_id (FK)`, `department_id (FK NULL)`, `description_enc`, `event_period_text`, `status`, `due_at`, `created_at`, `closed_at` | No `user_id` column for anonymous cases; `submitted_by_user_id` nullable and strictly `NULL` when `mode = 'anonymous'`. |
| `complaint_identity_vault` | `id (UUID PK)`, `complaint_id (FK UNIQUE)`, `user_id (FK NULL)`, `identity_payload_enc`, `preferred_channel`, `created_at` | Encrypted PII separated from `complaints`; separate read permission & mandatory audit on access. |
| `anonymous_tracking_credentials` | `id (UUID PK)`, `complaint_id (FK UNIQUE)`, `secret_hash`, `failed_attempts`, `locked_until`, `revoked_at`, `expires_at`, `created_at` | Stores Argon2id/HMAC-SHA256 hash of one-time secret; brute-force lockout built in. |
| `complaint_attachments` | `id (UUID PK)`, `complaint_id (FK)`, `storage_key`, `original_filename_sanitized`, `mime_type`, `size_bytes`, `sha256_hash`, `scan_status (pending/clean/quarantined)`, `visibility (internal/applicant_safe)`, `uploaded_at` | Files stored outside webroot; blocked from download unless `scan_status = 'clean'`. |
| `complaint_status_history` | `id (UUID PK)`, `complaint_id (FK)`, `from_status`, `to_status`, `changed_by_user_id (FK)`, `reason`, `created_at` | Immutable history; no `DELETE` allowed. |
| `complaint_assignments` | `id (UUID PK)`, `complaint_id (FK)`, `assignee_user_id (FK NULL)`, `assignee_department_id (FK NULL)`, `assigned_by_user_id (FK)`, `coi_checked (BOOL)`, `coi_notes`, `justification`, `active (BOOL)`, `created_at` | Enforces conflict-of-interest attestation before assignment. |
| `complaint_messages` | `id (UUID PK)`, `complaint_id (FK)`, `author_type (applicant/staff)`, `author_user_id (FK NULL)`, `visibility (internal_note/applicant_visible)`, `body_enc`, `created_at` | Strictly separates internal staff notes from applicant-visible replies. |
| `risk_register` | `id (UUID PK)`, `organization_id (FK)`, `department_id (FK)`, `process_name`, `risk_category`, `description`, `root_cause`, `potential_impact`, `owner_user_id (FK)`, `status`, `created_at` | Central corruption risk registry. |
| `risk_assessments` | `id (UUID PK)`, `risk_id (FK)`, `assessment_type (inherent/residual)`, `probability_score`, `impact_score`, `overall_level`, `methodology_version`, `rationale`, `assessed_by_user_id (FK)`, `assessed_at` | Tracks inherent vs residual risk over time. |
| `action_plans` / `preventive_measures` | `id (UUID PK)`, `organization_id (FK)`, `risk_id (FK NULL)`, `title`, `owner_user_id (FK)`, `due_at`, `status`, `evidence_attachment_key`, `comment`, `updated_at` | Preventive measures, deadlines, proof documents, and executive progress tracking. |
| `notifications` | `id (UUID PK)`, `organization_id (FK)`, `recipient_user_id (FK)`, `event_type`, `channel (in_app/email/sms)`, `safe_title`, `entity_ref`, `delivery_status`, `read_at`, `created_at` | Strictly forbids complaint text, PII, or evidence inside notification payloads. |
| `audit_logs` / `security_events` | `id (BIGSERIAL PK)`, `organization_id (FK)`, `actor_user_id (FK NULL)`, `actor_role`, `action`, `object_type`, `object_id`, `outcome (allow/deny/error)`, `ip_hash`, `prev_hash`, `entry_hash`, `created_at` | Append-only hash-chained audit trail; zero secrets/complaint bodies logged. |
| `public_reports` | `id (UUID PK)`, `organization_id (FK)`, `period_label`, `title_uz`, `title_ru`, `title_en`, `summary_json`, `published_by_user_id (FK)`, `published_at`, `is_published` | Verified, anonymized public transparency reports. |
| `system_settings` | `id (UUID PK)`, `organization_id (FK)`, `key`, `value_json`, `updated_by_user_id (FK)`, `updated_at` | SLAs, aggregation thresholds, language toggles, retention config. |

---

## 5. Indexing Strategy
- `complaints(organization_id, status, created_at DESC)` — triage & case queues.
- `complaints(organization_id, category_id, department_id)` — filtered analytics.
- `complaints(public_number)` — unique lookup for anonymous tracking.
- `complaint_assignments(assignee_user_id, active)` — fast caseworker "My Assigned Cases" isolation.
- `audit_logs(organization_id, created_at DESC)` and `(object_type, object_id)` — auditor review & security alerting.
