$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Frontend = Join-Path $Root "frontend"
Set-Location $Frontend
if (-not (Test-Path (Join-Path $Frontend "node_modules"))) {
    Write-Host "Frontend packages are not installed. Run .\setup.ps1 from the project root first." -ForegroundColor Yellow
    exit 1
}
npm.cmd run dev
