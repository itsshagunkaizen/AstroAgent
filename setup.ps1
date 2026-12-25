$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$VenvPython = Join-Path $Backend ".venv\Scripts\python.exe"

Write-Host "== AstroAgent setup ==" -ForegroundColor Cyan

if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating backend virtual environment..." -ForegroundColor Yellow
    py -3.13 -m venv (Join-Path $Backend ".venv")
    if ($LASTEXITCODE -ne 0) { throw "Could not create the Python virtual environment. Install Python 3.13 and retry." }
}

Write-Host "Installing backend dependencies..." -ForegroundColor Yellow
& $VenvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "Could not upgrade pip." }
& $VenvPython -m pip install -r (Join-Path $Backend "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Backend dependency installation failed. Read the pip error above." }

Write-Host "Running backend tests..." -ForegroundColor Yellow
Push-Location $Backend
try {
    & $VenvPython -m pytest -q --ignore=_migration_backups
    if ($LASTEXITCODE -ne 0) { throw "Backend tests failed. Review the pytest output above." }
} finally { Pop-Location }

Write-Host "Installing frontend dependencies..." -ForegroundColor Yellow
Push-Location $Frontend
try {
    npm.cmd ci
    if ($LASTEXITCODE -ne 0) { throw "Frontend dependency installation failed. Check Node.js and internet connectivity." }
    npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw "Frontend production build failed. Review the build output above." }
} finally { Pop-Location }

Write-Host "Setup completed. Start backend and frontend in separate terminals using the start scripts." -ForegroundColor Green
