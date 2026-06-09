# Start Argentina FX Intelligence locally (no Docker required)
$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$Tools = "$Root\.tools"

function Add-ToPath($dir) {
    if (Test-Path $dir) { $env:PATH = "$dir;$env:PATH" }
}

Add-ToPath "$Tools\git\cmd"
Add-ToPath "$Tools\bin"
Add-ToPath "$Tools\node"
Add-ToPath "$Tools\postgres\pgsql\bin"

Set-Location $Root

# --- PostgreSQL ---
$pgData = "$Tools\pgdata"
$pgBin = "$Tools\postgres\pgsql\bin"
if (-not (Test-Path "$pgBin\pg_ctl.exe")) {
    Write-Host "PostgreSQL not found. Run setup-local.ps1 first."
    exit 1
}

$pgRunning = & "$pgBin\pg_isready.exe" -h localhost -p 5432 2>$null
if ($LASTEXITCODE -ne 0) {
    if (-not (Test-Path $pgData)) {
        & "$pgBin\initdb.exe" -D $pgData -U argfx --auth-local=trust --auth-host=trust
    }
    Start-Process -FilePath "$pgBin\pg_ctl.exe" -ArgumentList "-D `"$pgData`" -l `"$Tools\pg.log`" start" -Wait -NoNewWindow
    Start-Sleep -Seconds 3
}

# Create database if missing
$dbExists = & "$pgBin\psql.exe" -h localhost -U argfx -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='argentina_fx'" 2>$null
if ($dbExists -ne "1") {
    & "$pgBin\createdb.exe" -h localhost -U argfx argentina_fx
    if ($LASTEXITCODE -ne 0) { Write-Host "Failed to create database"; exit 1 }
}

# Copy .env for backend
Copy-Item "$Root\.env" "$Root\backend\.env" -Force -ErrorAction SilentlyContinue

# --- Backend ---
Set-Location "$Root\backend"
if (-not (Test-Path "venv")) {
    python -m venv venv
    .\venv\Scripts\pip install -r requirements.txt -q
}

$env:DATABASE_URL = "postgresql://argfx@localhost:5432/argentina_fx"
.\venv\Scripts\alembic.exe upgrade head

Write-Host "Starting backend on http://localhost:8000 ..."
Start-Process -FilePath ".\venv\Scripts\uvicorn.exe" `
    -ArgumentList "app.main:app --host 0.0.0.0 --port 8000" `
    -WorkingDirectory "$Root\backend" `
    -WindowStyle Hidden

Start-Sleep -Seconds 5

# --- Frontend ---
Set-Location "$Root\frontend"
if (-not (Test-Path "node_modules")) {
    npm install
}
$env:NEXT_PUBLIC_API_URL = "http://localhost:8000"
Write-Host "Starting frontend on http://localhost:3000 ..."
Start-Process -FilePath "npm" -ArgumentList "run dev" -WorkingDirectory "$Root\frontend" -WindowStyle Hidden

Start-Sleep -Seconds 8

# --- Initial pipeline ---
Write-Host "Running initial data pipeline..."
try {
    Invoke-RestMethod -Uri "http://localhost:8000/api/v1/pipeline/run?async_run=false" -Method POST -TimeoutSec 300
    Write-Host "Pipeline completed."
} catch {
    Write-Host "Pipeline started in background or still running: $($_.Exception.Message)"
    Invoke-RestMethod -Uri "http://localhost:8000/api/v1/pipeline/run" -Method POST -ErrorAction SilentlyContinue
}

Write-Host ""
Write-Host "========================================="
Write-Host " Argentina FX Intelligence is running!"
Write-Host " Dashboard:  http://localhost:3000"
Write-Host " API Docs:   http://localhost:8000/docs"
Write-Host "========================================="
