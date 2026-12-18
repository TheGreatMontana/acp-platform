# UACP — Project Overview & Repository Audit Summary

**Target System:** University Anti-Corruption Platform (UACP)  
**Primary Organization (v1):** Bukhara State University (BuxDU / БухГУ)  
**Scalability Target:** Multi-tenant architecture for future university onboarding without data mixing  
**Audit Date:** 2026-12-15  
**Baseline Specification:** *UACP — Техническое задание, архитектурные требования, пользовательские сценарии и инструкции для Antigravity* (13 pages)

---

## 1. Current Workspace Inventory

The workspace (`c:\Programming\Antigravity\Corruption`) is **not currently a Git repository** (`.git` is absent) and contains **two separate, unintegrated prototypes** plus competition presentation artifacts:

### A. Backend & Bot Prototype — `ai_anticorrupt_v2/`
- **Stack:** Python 3.11, FastAPI, Uvicorn, SQLite (`data_v3.db` + legacy `data.db`, `data_v2.db`, `app/app/data.db`), Jinja2 server-rendered HTML (`portal.html`, `admin.html`), Aiogram 3 (`bot/bot.py`), Scikit-learn (`ml/train_nlp.py` -> `models/tfidf_lr.joblib`).
- **Implemented Capabilities:**
  - Single-language (Uzbek Latin) anonymous web submission form (`/`), duplicate-text rejection, and 6-digit code lookup.
  - Scikit-learn TF-IDF + LogisticRegression classifier (5 categories including spam quarantine) trained on 110 synthetic samples.
  - Commission panel (`/admin`) with 3 demo roles (`superadmin`, `moderator`, `auditor`), status updates (`Yangi`, `Tekshiruvda`, `Hal qilindi`), reply field, blocked `DELETE` endpoint (HTTP 403), basic `audit_logs` table, and CSV export.
  - Telegram bot (`bot/bot.py`) for anonymous text submission, `/status <code>`, and `/stats`.
- **Critical Technical Debt & Risks:**
  - **Exposed secrets:** Real Telegram `BOT_TOKEN` and `ADMIN_ID` appear in plaintext in `.env`, `.env.example`, `docker-compose.yml`, and `ai_anticorrupt_project_by_tgm.zip`.
  - **Broken authentication/authorization:** `X-Admin-Role` HTTP header is trusted directly from the client without server-side session/JWT validation; demo passwords (`"123"`) are hardcoded in `app/main.py`.
  - **Plaintext tracking secret:** 6-digit `case_code` is stored in plaintext inside `complaints` rather than as a salted cryptographic hash in a dedicated table.
  - **Broken containerization:** `app/Dockerfile` uses `COPY ../requirements.txt` (invalid for `./app` context); `docker-compose.yml` has invalid env syntax `${[REDACTED_LEGACY_BOT_TOKEN] and references a missing `bot/Dockerfile`.
  - **Duplicate/stale files:** Nested `app/app/data.db`, `app/app/templates/admin.html`, and multiple `.db` files.
  - **No tests, no migrations, no PostgreSQL.**

### B. Frontend Prototype — `unishield-ai/`
- **Stack:** React 19, Vite 8, Tailwind CSS v4, Lucide React, JavaScript (not TypeScript), `vite-plugin-singlefile`.
- **Implemented Capabilities:**
  - Client-only interactive demo (`ShaffofOTM` / earlier `UniShield AI`) using in-memory synthetic data (`shaffofData.js`) and client-side SHA-256 chain simulation (`cryptoChain.js`).
- **Critical Technical Debt & Risks:**
  - No backend API integration, no authentication, no TypeScript, no automated tests.
  - Contains dead/legacy files from earlier iterations (`demoData.js`, `anomalyEngine.js`, `triageEngine.js`, `DashboardView.jsx`, `HemisDetectorView.jsx`, `AuditChainView.jsx`, `WhistleblowerView.jsx`).
  - Scope differs from UACP ТЗ (focused on HEMIS grade anomaly demo rather than full UACP Case Management, Risk Register, Action Plans, RBAC, and trilingual Public Portal).

### C. Root Artifacts
- `AI_ANTICORRUPTION_SYSTEM.pptx`, `AI_AntiCorruption_2.0_Taqdimot.pptx`, `ShaffofOTM_Taqdimot.pptx`, `ShaffofOTM_Demo.html`, `build_presentation.py`, `build_v2_presentation.py`, `HIMOYA_REJASI.md`, `ai_anticorrupt_project_by_tgm.zip`.

---

## 2. Stack Viability Assessment

Per Section 8 of the UACP specification (*"If a working stack exists, evaluate its suitability first; justify migration and request approval"*):
- **Backend (`Python + FastAPI`):** **VIABLE & MATCHES TARGET.** Keep Python + FastAPI, and evolve from single-file SQLite `app/main.py` into a modular monolith with **SQLAlchemy 2.x + Alembic + PostgreSQL + Pydantic v2 + Pytest**.
- **Frontend (`React + Vite + Tailwind CSS`):** **VIABLE BASE, NEEDS MIGRATION TO TYPESCRIPT.** `unishield-ai/` already uses React + Vite + Tailwind CSS, but uses plain JS and non-UACP demo screens. Recommend creating a clean `frontend/` (React + TypeScript + Vite + Tailwind CSS) or migrating `unishield-ai/` only after approval.
- **ML Classifier & Telegram Bot:** **OPTIONAL / OUT-OF-SCOPE FOR CORE UACP v1** unless explicitly approved by BuxDU (the UACP ТЗ specifies that external messaging channels require provider selection & approval, and automated guilt/scoring is forbidden; ML categorization may only be used as an internal non-binding triage helper if approved).
