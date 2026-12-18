# UACP — User Roles & Permissions Matrix (RBAC)

## 1. Authorization Model
- **Deny-by-default** enforced strictly on the **backend server** (UI visibility is cosmetic only).
- **Least privilege:** Role membership alone never grants blanket access to all cases or PII.
- **Multi-layered checks:**
  1. **Tenant check:** `resource.organization_id == caller.organization_id`.
  2. **Permission check:** Caller's role(s) include the required atomic permission.
  3. **Object-level check:** Prevents IDOR (e.g., Student sees only own identified cases; Caseworker sees only actively assigned cases; Management sees aggregated analytics unless explicitly granted a separate case-detail permission).

---

## 2. Role Definitions (ТЗ Section 2)

| Role Code | Display Name (RU / UZ) | Core Scope | Explicit Prohibitions |
|---|---|---|---|
| `guest` | Гость / Mehmon | Public portal, anonymized stats, anonymous intake, secret-code tracking | No access to internal panels, other cases, or user directories. |
| `student` | Студент / Talaba | Personal cabinet, identified submission, view own cases & authorized replies | Cannot view other users' cases, internal notes, or staff data. |
| `employee` | Сотрудник / Xodim | Personal cabinet, identified submission, view own cases & permitted info | Cannot view unrelated departmental cases or audit logs. |
| `caseworker` | Ответственный исполнитель / Mas‘ul ijrochi | View & work **only on assigned cases**, add internal notes, send applicant-safe info requests, draft conclusions | Cannot view unassigned cases, cannot delete history, cannot access system admin or audit modification. |
| `anticorruption_unit` | Антикоррупционное подразделение / KQKBB | Triage queue, COI check, assign/transfer cases, SLA control, risk register, action plans, reports | Cannot delete audit/status history; identity vault reads are audited. |
| `management` | Руководство / Rahbariyat | Executive aggregated dashboard, SLA/overdue overview, risk & action-plan oversight | **No automatic access to case details** (requires separate audited permission); never sees anonymous identity. |
| `admin` | Администратор / Tizim administratori | Manage users, roles, permissions, departments, categories, languages, public CMS, system settings | **MUST NOT automatically access confidential case contents or identity vault** (ТЗ Section 2 & 13). |
| `auditor` | Системный аудитор / Tizim auditori | Read & verify `audit_logs`, `security_events`, access/export reports, hash-chain verification | Strictly read-only on domain & audit data; cannot alter or delete logs. |

---

## 3. Atomic Permissions Matrix

| Permission Code | Guest | Student / Employee | Caseworker | Anti-Corruption Unit | Management | Admin | Auditor |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `public.read` | Allow | Allow | Allow | Allow | Allow | Allow | Allow |
| `intake.submit_anonymous` | Allow | Allow | Allow | Allow | Allow | Allow | Allow |
| `intake.submit_identified` | Deny | Allow | Allow | Allow | Allow | Deny | Deny |
| `cases.read_own` | Track code | Allow (own) | Allow (own) | Allow (own) | Allow (own) | Deny | Deny |
| `cases.read_assigned` | Deny | Deny | Allow (assigned) | Allow | Deny | **Deny** | Deny |
| `cases.triage_and_assign` | Deny | Deny | Deny | Allow | Deny | **Deny** | Deny |
| `cases.update_status` | Deny | Deny | Allow (assigned) | Allow | Deny | **Deny** | Deny |
| `cases.read_internal_notes` | Deny | Deny | Allow (assigned) | Allow | Opt-in* | **Deny** | Deny |
| `complaints.view_identity` | Deny | Own only | Opt-in* (assigned) | Allow (audited) | Deny | **Deny** | Deny |
| `attachments.download` | Own safe | Own safe | Allow (assigned, clean) | Allow (clean) | Deny | **Deny** | Deny |
| `risks.manage` | Deny | Deny | Read | Allow | Read | Deny | Read |
| `action_plans.manage` | Deny | Deny | Update assigned | Allow | Read | Deny | Read |
| `analytics.read_aggregated` | Public safe | Public safe | Scoped | Allow | Allow | Deny | Read |
| `system.manage_users_roles` | Deny | Deny | Deny | Deny | Deny | Allow | Deny |
| `system.manage_dictionaries` | Deny | Deny | Deny | Suggest | Deny | Allow | Deny |
| `audit.read_and_export` | Deny | Deny | Deny | Deny | Deny | Deny | Allow |

*\*Opt-in permissions require explicit university policy approval and per-access justification logged in `audit_logs`.*

---

## 4. Privilege Escalation & Conflict-of-Interest Guards
- **Role Change Control:** Assigning or modifying privileged roles (`anticorruption_unit`, `management`, `admin`, `auditor`) triggers a `CRITICAL` security event in `security_events` and requires MFA re-verification.
- **Conflict of Interest (COI):** Before assigning a case to a `caseworker`, the Anti-Corruption Unit must confirm COI check (`coi_checked = true`) and record justification; a user cannot be assigned a case targeting their own department without explicit documented override `[NEEDS DECISION: COI policy]`.
- **Self-Audit Prevention:** System Administrators cannot modify or delete `audit_logs`; Auditors cannot modify cases or user roles.
