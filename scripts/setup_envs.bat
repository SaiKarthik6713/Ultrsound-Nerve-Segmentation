@echo off
setlocal enabledelayedexpansion
title SmartNerve AI — Environment Setup

echo ===================================================
echo  SmartNerve AI — Environment Setup
echo  Python 3.10 / 3.11 required
echo  Node.js 18+ required
echo ===================================================
echo.

:: -------------------------------------------------------
:: 1. Verify Python version (must be 3.10 or 3.11)
:: -------------------------------------------------------
echo [1/5] Verifying Python version...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo         Download from https://www.python.org/downloads/
    pause & exit /b 1
)

for /f "tokens=2 delims= " %%v in ('python --version 2^>^&1') do set PY_VER=%%v
for /f "tokens=1,2 delims=." %%a in ("!PY_VER!") do (
    set PY_MAJOR=%%a
    set PY_MINOR=%%b
)

if "!PY_MAJOR!" neq "3" (
    echo [ERROR] Python 3 is required. Found: !PY_VER!
    pause & exit /b 1
)
if !PY_MINOR! lss 10 (
    echo [ERROR] Python 3.10 or 3.11 required. Found: !PY_VER!
    echo         Download from https://www.python.org/downloads/
    pause & exit /b 1
)
if !PY_MINOR! gtr 11 (
    echo [WARNING] Python !PY_VER! detected. Recommended: 3.10 or 3.11 for PyTorch compatibility.
    echo           Press any key to continue anyway, or Ctrl+C to abort.
    pause >nul
)
echo          Python !PY_VER! OK


:: -------------------------------------------------------
:: 2. Verify Node.js
:: -------------------------------------------------------
echo.
echo [2/5] Verifying Node.js...
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js is not installed or not in PATH.
    echo         Download from https://nodejs.org/
    pause & exit /b 1
)
for /f %%v in ('node --version') do set NODE_VER=%%v
echo          Node.js !NODE_VER! OK


:: -------------------------------------------------------
:: 3. Verify MongoDB is reachable
:: -------------------------------------------------------
echo.
echo [3/5] Checking MongoDB...
sc query MongoDB >nul 2>&1
if %errorlevel% equ 0 (
    net start MongoDB >nul 2>&1
    echo          MongoDB service found and started.
) else (
    echo [WARNING] MongoDB service not found. Ensure MongoDB is running on localhost:27017.
    echo           The backend will still start but DB features will be disabled.
)


:: -------------------------------------------------------
:: 4. Create Python virtual environment and install packages
:: -------------------------------------------------------
echo.
echo [4/5] Setting up Python virtual environment...

if not exist "backend\venv" (
    echo          Creating backend\venv...
    python -m venv backend\venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause & exit /b 1
    )
) else (
    echo          backend\venv already exists — skipping creation.
)

echo          Upgrading pip...
call backend\venv\Scripts\python -m pip install --upgrade pip --quiet

echo          Installing backend dependencies...
call backend\venv\Scripts\pip install -r backend\requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] pip install failed. Check backend\requirements.txt and your internet connection.
    pause & exit /b 1
)
echo          Python dependencies installed OK


:: -------------------------------------------------------
:: 5. Install Node.js frontend dependencies
:: -------------------------------------------------------
echo.
echo [5/5] Installing frontend Node.js packages...
cd frontend
call npm install
if %errorlevel% neq 0 (
    echo [ERROR] npm install failed. Check frontend\package.json.
    cd ..
    pause & exit /b 1
)
cd ..
echo          Node.js dependencies installed OK


:: -------------------------------------------------------
:: Done
:: -------------------------------------------------------
echo.
echo ===================================================
echo  SETUP COMPLETE
echo.
echo  To start all services:
echo      scripts\run_all.bat
echo.
echo  To run E2E tests:
echo      backend\venv\Scripts\python scripts\e2e_test.py
echo ===================================================
pause
endlocal
