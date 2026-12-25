$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Database = Join-Path $Root "backend\astroagent.db"
if (-not (Test-Path $Database)) {
    Write-Host "No existing database found; nothing to back up." -ForegroundColor Yellow
    exit 0
}
$Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$Destination = Join-Path $Root "backend\backups\astroagent-$Stamp.db"
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Destination) | Out-Null
Copy-Item -LiteralPath $Database -Destination $Destination
Write-Host "Database backup created: $Destination" -ForegroundColor Green
