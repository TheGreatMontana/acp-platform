# UACP — Core User Flows

All flows enforce server-side authorization and privacy boundaries. **Note:** This document specifies UX/UI interaction flows only; backend API integration occurs in PROMPT 03–04.

---

## Flow 1: Anonymous Complaint Submission & One-Time Secret Handling

```mermaid
sequenceDiagram
    actor Guest
    participant UI as Intake Form (/submit)
    participant API as Backend (/api/v1/intake/anonymous)

    Guest->>UI: Opens /submit (no login required), selects "Anonymous"
    UI-->>Guest: Shows [LEGAL REVIEW PENDING - DRAFT NOTICE] & anonymity limits
    Guest->>UI: Fills category, optional dept, description, optional file, checks consent
    UI->>UI: Client validation (required fields, MIME/size check)
    UI->>API: POST /api/v1/intake/anonymous (no session/user_id attached)
    API-->>UI: 201 Created { public_number, tracking_secret } (hash stored in DB)
    UI-->>Guest: Full-screen one-time receipt: "Copy & save secret NOW — cannot be recovered"
    Guest->>UI: Confirms "I have saved my code" -> clears secret from memory
```

**Edge Cases Handled:**
- **Rate limit (429):** Friendly localized wait notice without exposing internal thresholds.
- **Disallowed file type / oversize:** Blocked client-side AND server-side with clear allowed-types hint.
- **Navigation away before saving:** Browser prompt warning that the secret cannot be shown again.

---

## Flow 2: Anonymous Case Tracking & Info-Request Reply

```mermaid
flowchart LR
    A["Guest opens /track"] --> B["Enters public_number + tracking_secret (masked)"]
    B --> C["POST /api/v1/tracking/verify"]
    C -->|Invalid| D["Generic error + remaining attempts notice (lockout on brute-force)"]
    C -->|Valid| E["Displays safe status timeline & applicant-visible messages ONLY"]
    E --> F{"Status == awaiting_info?"}
    F -->|Yes| G["Shows secure reply box -> POST /api/v1/tracking/messages"]
    F -->|No| H["Read-only status view"]
```

---

## Flow 3: Identified Complaint & Personal Cabinet
1. Student/Employee logs in at `/login` (`POST /api/v1/auth/login`).
2. Navigates to `/submit` (mode defaults to `Identified`) or `/app/cabinet` -> **New Complaint**.
3. Backend creates `complaints` row + separate encrypted `complaint_identity_vault` record.
4. Applicant views all their own identified complaints in `/app/cabinet` and reads authorized replies in `/app/cabinet/complaints/:id` (strictly own cases; zero internal notes).

---

## Flow 4: Case Triage, COI Check, Assignment & Lifecycle (Anti-Corruption Unit -> Caseworker)

```mermaid
flowchart TD
    Q["1. New case arrives in Triage Queue (/app/unit/triage)"]
    Q --> R["2. Unit Officer opens Case Detail (/app/cases/:id) -> Initial Review"]
    R --> COI["3. Clicks 'Assign': Mandatory COI Attestation checkbox + Justification"]
    COI --> ASG["4. POST /api/v1/cases/:id/assign -> Status becomes 'assigned'"]
    ASG --> CW["5. Caseworker sees ONLY assigned case in /app/workspace/assigned"]
    CW --> WORK["6. Adds Internal Notes (staff-only) OR sends Applicant-Visible Info Request"]
    WORK --> DEC["7. Prepares Conclusion & Formal Status Transition (with mandatory reason)"]
    DEC --> CLS["8. Closed -> Immutable entry in complaint_status_history + Audit Log"]
```

**Identity Vault Rule:** For identified cases, the complainant's name/contact is **hidden by default** behind a `"Reveal Identity (Audited)"` button. Clicking it calls `GET /api/v1/cases/:id/identity`, verifies `complaints.view_identity`, and writes an immutable `audit_logs` entry.

---

## Flow 5: Privileged Login (MFA), Admin Isolation & Auditor Verification
1. **Admin / Auditor / Management / Unit** enters email + password on `/login` -> prompted for 6-digit TOTP MFA code (`/mfa`).
2. **System Admin (`/app/admin/*`):** Manages users, roles, departments, categories, and public CMS. Has **zero menu links and zero API access** to `/api/v1/cases` or `/api/v1/cases/:id/identity`.
3. **Management (`/app/management`):** Views aggregated KPIs, SLA overdue rate, risk overview, and action-plan progress. Cannot open individual case text unless explicitly granted a separate audited permission.
4. **System Auditor (`/app/audit`):** Reviews `audit_logs` and `security_events`, clicks **"Verify Hash Chain"** to confirm zero log tampering, and exports audited CSV/JSON reports.
