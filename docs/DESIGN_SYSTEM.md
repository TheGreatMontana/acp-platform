# UACP — Design System Specification

**Visual Direction:** Modern Institutional / Digital Governance (ТЗ Section 9)  
**Character:** Authoritative, calm, accessible, high-clarity enterprise governance UI. Public portal looks like an official Bukhara State University resource; internal workspaces look like a disciplined compliance/case-management platform.

---

## 1. Color Tokens (WCAG AA Verified)

| Role | Token Name | Hex | Usage |
|---|---|---|---|
| **Page Canvas** | `--bg-canvas` | `#F8FAFC` | Main light-gray application background |
| **Surface / Card** | `--bg-surface` | `#FFFFFF` | Cards, tables, modals, form containers |
| **Subtle Surface** | `--bg-subtle` | `#F1F5F9` | Table headers, secondary panels, code chips |
| **Primary Navy** | `--color-primary` | `#0B1F3A` | Primary buttons, active institutional headers, sidebar shell |
| **Primary Hover** | `--color-primary-hover` | `#16335B` | Interactive hover state on navy controls |
| **Accent Teal** | `--color-accent` | `#0F766E` | Secondary institutional highlights, active tab underline, links |
| **Accent Soft** | `--color-accent-soft` | `#CCFBF1` | Subtle accent pills and verified badges |
| **Text Primary** | `--text-primary` | `#0F172A` | Headings and primary body copy (contrast > 15:1 on white) |
| **Text Secondary** | `--text-secondary` | `#475569` | Captions, table metadata, helper text (contrast > 7:1 on white) |
| **Border Default** | `--border-default` | `#E2E8F0` | 1px crisp structural dividers and card outlines |
| **Success (Emerald)** | `--status-success` | `#059669` / `#ECFDF5` | Verified chain, closed/completed, clean attachment scan |
| **Warning (Amber)** | `--status-warning` | `#B45309` / `#FFFBEB` | Approaching SLA (80%), pending legal review, awaiting info |
| **Danger (Crimson)** | `--status-danger` | `#BE123C` / `#FFF1F2` | Overdue SLA (100%), validation errors, high risk (13–25), security alerts |

### Strict Visual Prohibitions (ТЗ Section 9)
- **NO** neon colors or saturated rainbow gradients.
- **NO** glassmorphism (`backdrop-blur` frosted cards over noisy backgrounds).
- **NO** heavy drop shadows (use `1px solid #E2E8F0` + subtle `shadow-xs` only for elevated modals/popovers).
- **NO** decorative animations (only subtle 150ms state transitions and functional loading spinners).

---

## 2. Typography (`Inter` + `JetBrains Mono`)
- **Primary Font:** `Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif` (supports Uzbek Latin, Cyrillic Russian, and English cleanly).
- **Monospace Font:** `JetBrains Mono, Consolas, monospace` — used strictly for `public_number`, one-time `tracking_secret`, UTC timestamps, SHA-256 hashes, and numeric KPIs (`tabular-nums`).

| Scale | Size / Line-Height | Weight | Usage |
|---|---|---|---|
| `H1` | `28px / 36px` | `700` | Public hero title / major page title |
| `H2` | `20px / 28px` | `700` | Workspace header / section title |
| `H3` | `16px / 24px` | `600` | Card header / modal title |
| `Body` | `14px / 22px` | `400` | Forms, complaint descriptions, table rows |
| `Caption / Label` | `12px / 16px` | `600` | Form labels, table column headers, metadata |

---

## 3. Spacing, Grid & Responsive Breakpoints
- **Base Unit:** `4px` (`4, 8, 12, 16, 20, 24, 32, 48px`).
- **Card Padding:** `20px–24px`; standard border radius: `8px` (inputs/buttons), `12px` (cards/modals).
- **Breakpoints:**
  - **Desktop (`>= 1280px`):** Fixed `260px` sidebar + max-width `1280px` workspace container; multi-column KPI/chart grids.
  - **Tablet (`768px–1279px`):** Collapsible sidebar drawer; 2-column KPI grid; horizontally scrollable data tables.
  - **Mobile (`< 768px`):** Top bar + slide-over navigation drawer; single-column stacked cards; full-width primary buttons (`min-height: 44px` touch target).

---

## 4. Universal UI States & Governance Markers
Every data-driven screen MUST implement all 4 states:
1. **Loading:** Structural skeleton rows/cards (never a blank white flash).
2. **Empty:** Clear icon + 1-sentence explanation + valid primary action (if permitted).
3. **Error:** Inline alert banner with actionable recovery (`Retry`) and localized message (never raw stack traces).
4. **Success:** Crisp confirmation banner or toast (and dedicated full-card confirmation for one-time `tracking_secret`).

**Mandatory Governance Badges (Development / Staging):**
- Top subtle banner: `DEV ENVIRONMENT — SYNTHETIC TEST DATA ONLY` (disabled only via explicit production config after legal sign-off).
- Unapproved legal notices: `[LEGAL REVIEW PENDING — DRAFT NOTICE]`.
- Temporary SLA/Risk values: subtle `DEV_DEFAULT` tag in admin configuration views.
