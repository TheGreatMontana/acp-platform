# UACP — Privacy & Anonymity Review (PROMPT 05)

**Date:** 2026-12-15  
**Status:** Development review on synthetic data only. Formal legal sign-off by BuxDU legal counsel is required prior to pilot launch.

---

## 1. Privacy Controls Verified
1. **Anonymous Submission Isolation:**
   - Requires zero registration, phone, email, or session linkage (`submitted_by_user_id = NULL`).
   - Creates zero rows in `complaint_identity_vault`.
   - Generates a non-sequential `public_number` (`UACP-YYYY-XXXXXXXX`) and a >=128-bit `tracking_secret` displayed **once** and stored exclusively as a salted Argon2id hash in `anonymous_tracking_credentials`.
   - Audit record for anonymous intake passes `client_ip=None` so no IP hash is tied to anonymous submission records.
2. **Identified Submission Separation:**
   - Identity attributes (`full_name`, `email`, `phone`, `department_id`) are AEAD-encrypted inside `complaint_identity_vault` separately from `complaints`.
   - Reading `GET /api/v1/cases/{id}/identity` requires dedicated `complaints.view_identity` permission and writes a mandatory entry to `audit_logs`.
3. **Applicant vs Internal Data Boundary:**
   - `POST /api/v1/tracking/verify` and `GET /api/v1/me/complaints/{id}` return only safe statuses and `applicant_visible` messages — internal staff notes (`internal_note`) and staff PII are never serialized.
4. **Redacted Notifications:**
   - `notifications` stores only `safe_title` (e.g., `"New case awaiting triage: UACP-2026-..."`) and `entity_ref` — zero complaint text, PII, evidence, or tracking secrets.
5. **Public Analytics Anti-Re-Identification:**
   - `GET /api/v1/public/stats` omits department breakdowns (`department_breakdown_published: false`) and suppresses any count `< 5` (`k = 5`, `DEV_DEFAULT`).
6. **Honest Anonymity Disclosure:**
   - Draft notices in `uz`, `ru`, `en` are prefixed with `[LEGAL REVIEW PENDING — DRAFT NOTICE]` and explicitly warn that technical anonymity can be affected by network infrastructure or attachment metadata.

---

## 2. Residual Privacy Risks & Legal Prerequisites
- **Attachment Metadata:** Uploaded PDF/JPEG files may still embed author/EXIF metadata unless stripped on upload; add automated EXIF/metadata scrubbing before pilot.
- **Cross-Filter Inference:** When period filters are added to public stats in future releases, verify complementary suppression so subtracting two time windows cannot expose a cell `< k`.
- **Uzbekistan Law Compliance:** BuxDU legal counsel must confirm compliance with the Law on Personal Data (database localization/registration in Uzbekistan), Law on Combating Corruption, Law on Conflict of Interest, retention periods (`retention_until`), and exact consent/false-allegation text before enabling `UACP_LEGAL_NOTICES_APPROVED=true`.
