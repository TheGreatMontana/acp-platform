@echo off
title UACP — University Anti-Corruption Platform (BuxDU)
echo ====================================================================
echo   UACP (BuxDU) — Backend (:8000) va Frontend (:5173) ishga tushmoqda
echo ====================================================================

start "UACP Backend API (:8000)" cmd /k "cd /d %~dp0backend && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
start "UACP Frontend UI (:5173)" cmd /k "cd /d %~dp0frontend && npm run dev -- --host 127.0.0.1 --port 5173 --strictPort"

timeout /t 3 /nobreak >nul
start http://127.0.0.1:5173/
echo Tayyor! Brauzerda http://127.0.0.1:5173/ ochildi.
