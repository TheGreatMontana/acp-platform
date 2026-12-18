# UACP — Reusable Component Library Specification

Target implementation stack: **React + TypeScript + Vite + Tailwind CSS** (accessible, keyboard-navigable, zero decorative non-working controls).

---

## 1. Layout & Shell Components
- `PublicLayout`: Top institutional navbar (BuxDU emblem, nav links, `UZ|RU|EN` switcher, Sign In CTA) + main container + official legal/privacy footer.
- `WorkspaceLayout`: Fixed left role-aware sidebar (collapsible drawer on tablet/mobile) + top utility bar (breadcrumbs, `DEV / SYNTHETIC` environment badge, notification bell with unread count, locale switcher, user menu).
- `PageHeader`: Standardized page title, 1-line subtitle, and right-aligned primary action slot.
- `PermissionGate`: Client-side convenience wrapper reading effective permission codes from `/api/v1/me` to hide unavailable UI controls (always backed by server-side 403 enforcement).

---

## 2. Core Data & Feedback Components
- `DataTable<T>`: Typed sortable/filterable table with sticky header, pagination, built-in `SkeletonRows` loading state, `EmptyState`, and `ErrorBanner` with retry button.
- `StatusBadge`: Semantic pill mapped strictly to official UACP lifecycle statuses (`new`, `initial_review`, `assigned`, `in_progress`, `awaiting_info`, `referred_external`, `decision_made`, `closed`, `rejected_with_reason`, `duplicate`, `redirected`, `suspended`) + risk levels (`Low 1–5`, `Medium 6–12`, `High 13–25`).
- `SlaIndicator`: Displays remaining time or overdue badge (`<80%` neutral, `80–99%` amber warning, `>=100%` crimson overdue) with optional `DEV_DEFAULT` tooltip in non-production.
- `KpiCard`: Clean white metric card (`1px solid #E2E8F0`) with label, `tabular-nums` value, and sub-label (no heavy gradients).
- `MinimalBarChart` / `TrendLineChart`: Accessible SVG/Recharts visualizations using navy/teal/slate palette; automatically displays `"< 5 (Hidden for privacy)"` when public suppression applies.
- `ToastNotification` & `AlertBanner`: Standardized `info`, `success`, `warning`, and `error` banners.

---

## 3. Domain-Specific Security & Governance Components
- `LegalNoticeBanner`: Displays localized consent/false-allegation text; visually highlights `[LEGAL REVIEW PENDING — DRAFT NOTICE]` in amber until legally approved.
- `OneTimeSecretCard`: High-contrast receipt shown **once** after anonymous submission, with copy-to-clipboard button, download `.txt` option (optional), and explicit `"I have saved my secret code"` acknowledgment checkbox before dismissal.
- `SecureFileUploader`: Drag-and-drop or file-picker with client-side MIME/extension/size validation, per-file upload progress, and explicit metadata privacy warning.
- `AttachmentChip`: Shows sanitized filename, size, SHA-256 prefix, and scan badge (`Pending scan`, `Clean — Download`, `Quarantined — Blocked`).
- `CaseTimeline`: Chronological vertical timeline rendering `complaint_status_history` (UTC timestamp, actor role, transition, mandatory reason).
- `IdentityVaultPanel`: Collapsed-by-default box on identified cases with `"Reveal Identity (Audited)"` button and audit notice (`"Access will be recorded in Audit Log"`).
- `CoiAssignmentModal`: Enforces selecting assignee + checking Conflict-of-Interest attestation + entering mandatory justification before enabling submit.
- `AuditChainBadge`: Displays live result of `GET /api/v1/audit/verify-chain` (`Chain Intact — N entries verified` vs `Integrity Violation Detected`).
- `MfaCodeInput`: Accessible 6-digit TOTP numeric input with paste support and auto-focus progression.
