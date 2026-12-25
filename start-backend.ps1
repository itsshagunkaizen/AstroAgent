$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Backend = Join-Path $Root "backend"
$Python = Join-Path $Backend ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { throw "Backend environment not found. Run .\setup.ps1 first." }
# Reuse the user's existing Windows environment variable without printing it.
if (-not $env:GROQ_API_KEY) {
    $env:GROQ_API_KEY = [Environment]::GetEnvironmentVariable("GROQ_API_KEY", "User")
}
if (-not $env:GROQ_API_KEY) {
    Write-Warning "GROQ_API_KEY is not configured. Local calculated tools are available, but cloud AI readings require a Groq key."
}
Set-Location $Backend
& $Python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
