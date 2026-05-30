# ===========================================================
# SmartNerve AI — Environment Setup (PowerShell)
# Run from the project root:  .\scripts\setup_envs.ps1
# ===========================================================

$ErrorActionPreference = "Stop"

Write-Host "===================================================" -ForegroundColor Cyan
Write-Host " SmartNerve AI — Environment Setup (PowerShell)"    -ForegroundColor Cyan
Write-Host " Python 3.10 / 3.11 required | Node.js 18+ required" -ForegroundColor Gray
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host ""

# -----------------------------------------------------------
# 1. Verify Python version
# -----------------------------------------------------------
Write-Host "[1/5] Verifying Python..." -ForegroundColor Yellow

try {
    $pyVersionStr = & python --version 2>&1
} catch {
    Write-Host "[ERROR] Python not found. Download from https://www.python.org/downloads/" -ForegroundColor Red
    exit 1
}

$pyVersion = ($pyVersionStr -replace "Python ","").Trim()
$parts     = $pyVersion -split "\."
$pyMajor   = [int]$parts[0]
$pyMinor   = [int]$parts[1]

if ($pyMajor -ne 3) {
    Write-Host "[ERROR] Python 3 required. Found: $pyVersion" -ForegroundColor Red
    exit 1
}
if ($pyMinor -lt 10) {
    Write-Host "[ERROR] Python 3.10 or 3.11 required. Found: $pyVersion" -ForegroundColor Red
    Write-Host "        PyTorch wheels are not available for earlier versions." -ForegroundColor Gray
    exit 1
}
if ($pyMinor -gt 11) {
    Write-Host "[WARNING] Python $pyVersion detected. Recommended: 3.10 or 3.11 for full PyTorch support." -ForegroundColor Yellow
    Write-Host "          Press Enter to continue or Ctrl+C to abort..." -ForegroundColor Gray
    Read-Host
}
Write-Host "         Python $pyVersion OK" -ForegroundColor Green


# -----------------------------------------------------------
# 2. Verify Node.js
# -----------------------------------------------------------
Write-Host ""
Write-Host "[2/5] Verifying Node.js..." -ForegroundColor Yellow

try {
    $nodeVersion = & node --version 2>&1
} catch {
    Write-Host "[ERROR] Node.js not found. Download from https://nodejs.org/" -ForegroundColor Red
    exit 1
}
Write-Host "         Node.js $nodeVersion OK" -ForegroundColor Green


# -----------------------------------------------------------
# 3. Check MongoDB
# -----------------------------------------------------------
Write-Host ""
Write-Host "[3/5] Checking MongoDB..." -ForegroundColor Yellow

$mongoService = Get-Service -Name "MongoDB" -ErrorAction SilentlyContinue
if ($mongoService) {
    if ($mongoService.Status -ne "Running") {
        Start-Service MongoDB -ErrorAction SilentlyContinue
        Write-Host "         MongoDB service started." -ForegroundColor Green
    } else {
        Write-Host "         MongoDB already running." -ForegroundColor Green
    }
} else {
    Write-Host "[WARNING] MongoDB service not found. Backend will start but DB features disabled." -ForegroundColor Yellow
}


# -----------------------------------------------------------
# 4. Python virtual environment
# -----------------------------------------------------------
Write-Host ""
Write-Host "[4/5] Setting up Python virtual environment..." -ForegroundColor Yellow

if (-not (Test-Path "backend\venv")) {
    Write-Host "         Creating backend\venv..."
    & python -m venv backend\venv
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERROR] Failed to create virtual environment." -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "         backend\venv already exists — skipping creation."
}

Write-Host "         Upgrading pip..."
& backend\venv\Scripts\python -m pip install --upgrade pip --quiet

Write-Host "         Installing backend requirements..."
& backend\venv\Scripts\pip install -r backend\requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] pip install failed." -ForegroundColor Red
    exit 1
}
Write-Host "         Python dependencies installed OK" -ForegroundColor Green


# -----------------------------------------------------------
# 5. Frontend Node.js packages
# -----------------------------------------------------------
Write-Host ""
Write-Host "[5/5] Installing frontend Node.js packages..." -ForegroundColor Yellow

Push-Location frontend
& npm install
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] npm install failed." -ForegroundColor Red
    Pop-Location
    exit 1
}
Pop-Location
Write-Host "         Node.js dependencies installed OK" -ForegroundColor Green


# -----------------------------------------------------------
# Done
# -----------------------------------------------------------
Write-Host ""
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host " SETUP COMPLETE"                                     -ForegroundColor Green
Write-Host ""
Write-Host " Start all services:  .\scripts\run_all.ps1"        -ForegroundColor White
Write-Host " Run E2E tests:       backend\venv\Scripts\python scripts\e2e_test.py"
Write-Host "===================================================" -ForegroundColor Cyan
