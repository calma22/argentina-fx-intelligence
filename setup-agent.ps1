# One-time agent dependencies: PostgreSQL portable + Python venv (no Node.js)
$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$Tools = "$Root\.tools"
New-Item -ItemType Directory -Force -Path $Tools | Out-Null

$pgDir = "$Tools\postgres"
if (-not (Test-Path "$pgDir\pgsql\bin\initdb.exe")) {
    Write-Host "Downloading PostgreSQL..."
    $pgZip = "$Tools\postgres.zip"
    Invoke-WebRequest -Uri "https://get.enterprisedb.com/postgresql/postgresql-16.6-1-windows-x64-binaries.zip" -OutFile $pgZip -UseBasicParsing
    Expand-Archive -Path $pgZip -DestinationPath $pgDir -Force
    Remove-Item $pgZip -Force -ErrorAction SilentlyContinue
    Write-Host "PostgreSQL installed."
}

Set-Location "$Root\backend"
if (-not (Test-Path "venv")) {
    python -m venv venv
}
.\venv\Scripts\pip install -r requirements.txt -q
Write-Host "Python dependencies installed."
