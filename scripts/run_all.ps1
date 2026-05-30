# ===========================================================
# SmartNerve AI — Launch All Services (PowerShell)
# Run from the project root:  .\scripts\run_all.ps1
# ===========================================================

$ProjectRoot = Split-Path -Parent $PSScriptRoot

# Verify we are in the right place
if (-not (Test-Path (Join-Path $ProjectRoot "backend\venv\Scripts\Activate.ps1"))) {
    Write-Host "[ERROR] Run from the project root. Expected: backend\venv\Scripts\Activate.ps1" -ForegroundColor Red
    exit 1
}

Write-Host "===================================================" -ForegroundColor Cyan
Write-Host " SmartNerve AI — Launching All Services"            -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan

# -----------------------------------------------------------
# MongoDB
# -----------------------------------------------------------
Write-Host "`nChecking MongoDB..." -ForegroundColor Yellow
$mongo = Get-Service -Name "MongoDB" -ErrorAction SilentlyContinue
if ($mongo) {
    if ($mongo.Status -ne "Running") { Start-Service MongoDB -ErrorAction SilentlyContinue }
    Write-Host "  MongoDB running." -ForegroundColor Green
} else {
    Write-Host "  [WARNING] MongoDB not found as service. Ensure port 27017 is available." -ForegroundColor Yellow
}

# -----------------------------------------------------------
# Flask Auth Service — Port 5000
# Launched from PROJECT ROOT via python -m so package imports resolve.
# -----------------------------------------------------------
Write-Host "`nStarting Flask Auth Service (port 5000)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$ProjectRoot'; & backend\venv\Scripts\Activate.ps1; python -m backend.app.auth_service"
) -WindowStyle Normal

Start-Sleep -Seconds 2

# -----------------------------------------------------------
# Flask AI Backend — Port 8000
# -----------------------------------------------------------
Write-Host "Starting Flask AI Backend (port 8000)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$ProjectRoot'; & backend\venv\Scripts\Activate.ps1; python -m backend.app.main"
) -WindowStyle Normal

Start-Sleep -Seconds 2

# -----------------------------------------------------------
# React / Vite Frontend — Port 5173
# -----------------------------------------------------------
Write-Host "Starting React Frontend (port 5173)..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$ProjectRoot\frontend'; npm run dev"
) -WindowStyle Normal

# -----------------------------------------------------------
# Summary
# -----------------------------------------------------------
Write-Host ""
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host " ALL SERVICES LAUNCHED"                             -ForegroundColor Green
Write-Host ""
Write-Host " Web interface : http://localhost:5173"             -ForegroundColor White
Write-Host " AI API health : http://localhost:8000/api/health"  -ForegroundColor White
Write-Host " Auth API      : http://localhost:5000/api/auth/me" -ForegroundColor White
Write-Host "===================================================" -ForegroundColor Cyan
