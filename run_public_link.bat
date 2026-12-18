@echo off
title ACP — Live Public HTTPS Demo Launcher
echo ====================================================================
echo   ACP (Anti-Corruption Platform) — Zapusk lokalno + Publichnaya HTTPS ssylka
echo ====================================================================

start "ACP Backend (:8000)" cmd /k "cd /d %~dp0backend && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
start "ACP Frontend (:5173)" cmd /k "cd /d %~dp0frontend && npm run dev -- --host 127.0.0.1 --port 5173 --strictPort"

timeout /t 4 /nobreak >nul
echo.
echo Podklyuchaem publichnuyu HTTPS ssylku (skopiiruyte https://....lhr.life nizhe):
echo Ne zakryvayte eto okno vo vremya prezentatsii!
echo.
ssh -o StrictHostKeyChecking=no -o ServerAliveInterval=30 -R 80:127.0.0.1:5173 nokey@localhost.run
