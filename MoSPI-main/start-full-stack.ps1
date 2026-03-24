# MoSPI Data Gateway - Full Stack Startup Script
# This script starts both frontend (React) and backend (FastAPI) servers

Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "    MoSPI Data Gateway - Full Stack Startup" -ForegroundColor Cyan
Write-Host "    Privacy-Enforced Statistical Data Platform" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is installed
Write-Host "[1/4] Checking Python installation..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "  ✓ Python found: $pythonVersion" -ForegroundColor Green
} else {
    Write-Host "  ✗ Python not found! Please install Python 3.8+" -ForegroundColor Red
    exit 1
}

# Check if Node.js is installed
Write-Host "[2/4] Checking Node.js installation..." -ForegroundColor Yellow
$nodeVersion = node --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "  ✓ Node.js found: $nodeVersion" -ForegroundColor Green
} else {
    Write-Host "  ✗ Node.js not found! Please install Node.js 16+" -ForegroundColor Red
    exit 1
}

# Install backend dependencies if needed
Write-Host "[3/4] Setting up backend..." -ForegroundColor Yellow
Set-Location backend
if (!(Test-Path ".\venv")) {
    Write-Host "  Creating virtual environment..." -ForegroundColor Gray
    python -m venv venv
}

Write-Host "  Activating virtual environment..." -ForegroundColor Gray
. .\venv\Scripts\Activate.ps1

Write-Host "  Installing Python dependencies..." -ForegroundColor Gray
pip install -r requirements.txt

Write-Host "  ✓ Backend setup complete" -ForegroundColor Green

# Start backend server in background
Write-Host "[4/4] Starting servers..." -ForegroundColor Yellow
Write-Host "  Starting FastAPI backend on port 5000..." -ForegroundColor Gray

$backendJob = Start-Job -ScriptBlock {
    Set-Location $using:PWD
    .\venv\Scripts\Activate.ps1
    python fastapi_integration.py
}

Start-Sleep -Seconds 3

# Check if backend started successfully
$backendRunning = $false
try {
    $response = Invoke-WebRequest -Uri "http://localhost:5000/health" -TimeoutSec 2 -ErrorAction SilentlyContinue
    if ($response.StatusCode -eq 200) {
        $backendRunning = $true
        Write-Host "  ✓ Backend server running on http://localhost:5000" -ForegroundColor Green
    }
} catch {
    Write-Host "  ⚠ Backend server starting (may take a moment)..." -ForegroundColor Yellow
}

# Go back to root and start frontend
Set-Location ..

Write-Host "  Starting React frontend on port 3000..." -ForegroundColor Gray
Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  SERVERS RUNNING" -ForegroundColor Green -NoNewline
Write-Host " (Press Ctrl+C to stop both servers)" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  Frontend: " -NoNewline -ForegroundColor White
Write-Host "http://localhost:3000" -ForegroundColor Cyan
Write-Host "  Backend:  " -NoNewline -ForegroundColor White
Write-Host "http://localhost:5000" -ForegroundColor Cyan
Write-Host "  API Docs: " -NoNewline -ForegroundColor White
Write-Host "http://localhost:5000/api/docs" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "✨ Navigate to Visual Filters in the UI to see privacy enforcement!" -ForegroundColor Green
Write-Host ""

# Start frontend (this will block until Ctrl+C)
try {
    npm start
} finally {
    # Cleanup: Stop backend when frontend stops
    Write-Host ""
    Write-Host "Stopping backend server..." -ForegroundColor Yellow
    Stop-Job -Job $backendJob
    Remove-Job -Job $backendJob
    Write-Host "All servers stopped. Goodbye!" -ForegroundColor Green
}
