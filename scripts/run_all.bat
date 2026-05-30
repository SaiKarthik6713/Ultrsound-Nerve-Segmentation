@echo off
title SmartNerve AI — Launch All Services

echo ===================================================
echo  SmartNerve AI — Launching All Services
echo ===================================================
echo.

:: Verify we are in the project root (backend folder must exist here)
if not exist "backend\venv\Scripts\activate" (
    echo [ERROR] Run this script from the project root directory.
    echo         Expected: backend\venv\Scripts\activate
    pause & exit /b 1
)

:: -------------------------------------------------------
:: Start MongoDB (attempt — non-fatal if not a service)
:: -------------------------------------------------------
echo Checking MongoDB...
sc query MongoDB >nul 2>&1
if %errorlevel% equ 0 (
    net start MongoDB >nul 2>&1
    echo   MongoDB service started.
) else (
    echo   [WARNING] MongoDB not registered as service. Ensure it is running on port 27017.
)

:: -------------------------------------------------------
:: Flask Auth Service  — Port 5000
:: Run from PROJECT ROOT so that import paths resolve correctly.
:: -------------------------------------------------------
echo.
echo Starting Flask Auth Service on port 5000...
start "SmartNerve Auth  (port 5000)" cmd /k "title Auth Service && cd /d %~dp0.. && call backend\venv\Scripts\activate && python -m backend.app.auth_service"

timeout /t 2 /nobreak >nul

:: -------------------------------------------------------
:: Flask AI Backend    — Port 8000
:: -------------------------------------------------------
echo Starting Flask AI Backend on port 8000...
start "SmartNerve Backend (port 8000)" cmd /k "title AI Backend && cd /d %~dp0.. && call backend\venv\Scripts\activate && python -m backend.app.main"

timeout /t 2 /nobreak >nul

:: -------------------------------------------------------
:: React / Vite Frontend — Port 5173
:: -------------------------------------------------------
echo Starting React Frontend on port 5173...
start "SmartNerve Frontend (port 5173)" cmd /k "title Frontend && cd /d %~dp0..\frontend && npm run dev"

echo.
echo ===================================================
echo  ALL SERVICES LAUNCHED
echo  Web interface: http://localhost:5173
echo  AI API:        http://localhost:8000/api/health
echo  Auth API:      http://localhost:5000/api/auth/me
echo ===================================================
pause
