# One-time setup: download portable PostgreSQL and Node.js
$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$Tools = "$Root\.tools"
New-Item -ItemType Directory -Force -Path $Tools | Out-Null

# Node.js
$nodeDir = "$Tools\node"
if (-not (Test-Path "$nodeDir\node.exe")) {
    Write-Host "Downloading Node.js..."
    $nodeZip = "$Tools\node.zip"
    Invoke-WebRequest -Uri "https://nodejs.org/dist/v20.18.1/node-v20.18.1-win-x64.zip" -OutFile $nodeZip -UseBasicParsing
    Expand-Archive -Path $nodeZip -DestinationPath "$Tools\node-tmp" -Force
    $extracted = Get-ChildItem "$Tools\node-tmp" -Directory | Select-Object -First 1
    New-Item -ItemType Directory -Force -Path $nodeDir | Out-Null
    Copy-Item "$($extracted.FullName)\*" $nodeDir -Recurse -Force
    Remove-Item $nodeZip, "$Tools\node-tmp" -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host "Node.js installed."
}

# PostgreSQL binaries
$pgDir = "$Tools\postgres"
if (-not (Test-Path "$pgDir\pgsql\bin\initdb.exe")) {
    Write-Host "Downloading PostgreSQL (this may take a few minutes)..."
    $pgZip = "$Tools\postgres.zip"
    Invoke-WebRequest -Uri "https://get.enterprisedb.com/postgresql/postgresql-16.6-1-windows-x64-binaries.zip" -OutFile $pgZip -UseBasicParsing
    Expand-Archive -Path $pgZip -DestinationPath $pgDir -Force
    Remove-Item $pgZip -Force -ErrorAction SilentlyContinue
    Write-Host "PostgreSQL installed."
}

# Python backend deps
Set-Location "$Root\backend"
if (-not (Test-Path "venv")) {
    Write-Host "Setting up Python virtual environment..."
    python -m venv venv
}
.\venv\Scripts\pip install -r requirements.txt -q
Write-Host "Python dependencies installed."

# .env
if (-not (Test-Path "$Root\.env")) {
    Copy-Item "$Root\.env.example" "$Root\.env"
}

Write-Host ""
Write-Host "Setup complete! Run: .\start-local.ps1"
