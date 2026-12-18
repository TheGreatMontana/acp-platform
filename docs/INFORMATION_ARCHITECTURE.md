# UACP — Information Architecture (IA)

## 1. Architectural Principles
- **Strict Zone Separation:** Public institutional portal (`/`) and authenticated internal workspaces (`/app/*`) use distinct layouts, navigation shells, and route guards.
- **Role-Aware Navigation:** Navigation items render strictly according to effective permissions returned by `GET /api/v1/me` (backend remains authoritative; direct URL access to unauthorized routes returns HTTP 403 and renders an Access Denied screen).
- **Trilingual Support (`uz` / `ru` / `en`):** Language switcher persists in top bar across all public and authenticated zones (`uz` = Uzbek Latin default, `ru` = Russian, `en` = English). All labels, validation errors, statuses, and empty states are localized.
- **No Sensitive Data in URLs:** Never pass tracking secrets, PII, or complaint text in query strings or URL fragments. Tracking verification uses `POST /api/v1/tracking/verify` with in-memory session state only.

---

## 2. Site & Workspace Map

```mermaid
flowchart TD
    ROOT["UACP Web Platform (uz / ru / en)"]
    PUB["1. Public Portal (/)"]
    AUTH["2. Auth (/login, /mfa)"]
    CAB["3. Personal Cabinet (/app/cabinet)"]
    CW["4. Caseworker Workspace (/app/workspace)"]
    ACU["5. Anti-Corruption Unit (/app/unit)"]
    MGT["6. Management (/app/management)"]
    ADM["7. System Admin (/app/admin)"]
    AUD["8. Audit & Security (/app/audit)"]

    ROOT --> PUB
    ROOT --> AUTH
    AUTH --> CAB
    AUTH --> CW
    AUTH --> ACU
    AUTH --> MGT
    AUTH --> ADM
    AUTH --> AUD

    PUB --> P1["Home (/)"]
    PUB --> P2["About & Rules (/about, /rules)"]
    PUB --> P3["News & Normative Docs (/news, /documents)"]
    PUB --> P4["Public Statistics & Reports (/statistics)"]
    PUB --> P5["Submit Complaint (/submit)"]
    PUB --> P6["Track Anonymous Case (/track)"]
```

---

## 3. Navigation Structure by Zone

### Zone A: Public Portal (Top Horizontal Header)
- **Brand:** BuxDU Emblem + `UACP` (links to `/`)
- **Primary Links:** Home (`/`), About & Rules (`/about`), Normative Docs & News (`/documents`), Public Statistics (`/statistics`)
- **Primary CTA:** `Submit Complaint` (`/submit`), `Track Status` (`/track`)
- **Utility:** Language Switcher (`UZ | RU | EN`), `Sign In` (`/login`)

### Zone B: Internal Application Shell (Left Fixed Sidebar + Top Utility Bar)
- **Top Bar:** Breadcrumbs, Active Organization Badge (`BuxDU` + `DEV / SYNTHETIC DATA` banner when non-prod), Notification Bell (`/app/notifications`), Language Switcher, User Profile & Sign Out.
- **Sidebar Sections (conditionally displayed per server-granted permissions):**
  - **My Cabinet (`student`, `employee`, all staff):** My Complaints, Notifications, Profile & Security
  - **Case Work (`caseworker`, `anticorruption_unit`):** Triage Queue (`anticorruption_unit`), Assigned Cases, All Unit Cases (`anticorruption_unit`)
  - **Prevention & Risks (`anticorruption_unit`, `management`, `auditor` read):** Risk Register, Action Plans
  - **Leadership (`management`, `anticorruption_unit`):** Executive Analytics, SLA & Overdue Monitor, Public Reports
  - **Administration (`admin` ONLY — zero case-content links):** Users, Roles & Permissions, Departments, Categories & SLAs, Public Content & Languages, System Settings
  - **Audit (`auditor` ONLY):** Audit Logs, Security Events, Chain Verification & Export
