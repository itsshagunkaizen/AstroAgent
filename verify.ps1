$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $Root "backend\.venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Backend virtual environment not found. Run .\setup.ps1 first."
}

Write-Host "== Backend tests ==" -ForegroundColor Cyan
Push-Location (Join-Path $Root "backend")
try {
    & $Python -m pytest -q --ignore=_migration_backups
    if ($LASTEXITCODE -ne 0) { throw "Backend tests failed." }
} finally { Pop-Location }

Write-Host "== Frontend production build ==" -ForegroundColor Cyan
Push-Location (Join-Path $Root "frontend")
try {
    if (-not (Test-Path (Join-Path (Get-Location) "node_modules"))) {
        throw "Frontend dependencies are missing. Run .\setup.ps1 first."
    }
    npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw "Frontend production build failed." }
} finally { Pop-Location }

Write-Host "Verification completed successfully." -ForegroundColor Green
