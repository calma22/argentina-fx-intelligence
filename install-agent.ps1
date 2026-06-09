# Argentina FX Intelligence — Windows Agent Installer
# Installs as a 24/7 Windows Service (auto-start on boot)
#Requires -RunAsAdministrator

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$ServiceName = "ArgentinaFXAgent"
$ServiceDisplay = "Argentina FX Intelligence Agent"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " Argentina FX Intelligence — Installer" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# --- Python check ---
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Host "ERROR: Python 3.12+ required. Install from https://python.org" -ForegroundColor Red
    exit 1
}
Write-Host "[OK] Python: $(python --version)"

# --- Config ---
$configPath = "$Root\config.json"
if (-not (Test-Path $configPath)) {
    Copy-Item "$Root\config.example.json" $configPath
    Write-Host "[!] Created config.json — edit it with your API keys and Telegram credentials"
}

# --- Setup dependencies + PostgreSQL ---
Write-Host "Setting up dependencies (first run may take several minutes)..."
& "$Root\setup-agent.ps1"

# --- NSSM (service wrapper) ---
$nssmDir = "$Root\.tools\nssm"
$nssm = "$nssmDir\nssm.exe"
if (-not (Test-Path $nssm)) {
    Write-Host "Downloading NSSM (service manager)..."
    New-Item -ItemType Directory -Force -Path $nssmDir | Out-Null
    $nssmZip = "$Root\.tools\nssm.zip"
    Invoke-WebRequest -Uri "https://nssm.cc/release/nssm-2.24.zip" -OutFile $nssmZip -UseBasicParsing
    Expand-Archive -Path $nssmZip -DestinationPath "$Root\.tools\nssm-tmp" -Force
    $nssmExe = Get-ChildItem "$Root\.tools\nssm-tmp" -Recurse -Filter "nssm.exe" |
        Where-Object { $_.DirectoryName -match "win64" } | Select-Object -First 1
    Copy-Item $nssmExe.FullName $nssm
    Remove-Item $nssmZip, "$Root\.tools\nssm-tmp" -Recurse -Force -ErrorAction SilentlyContinue
}

# --- Register Windows Service ---
$pythonExe = "$Root\backend\venv\Scripts\python.exe"
$runnerScript = "$Root\agent\runner.py"

# Remove existing service if present
$existing = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "Stopping existing service..."
    & $nssm stop $ServiceName 2>$null
    & $nssm remove $ServiceName confirm 2>$null
    Start-Sleep -Seconds 2
}

Write-Host "Registering Windows Service: $ServiceName"
& $nssm install $ServiceName $pythonExe $runnerScript
& $nssm set $ServiceName DisplayName $ServiceDisplay
& $nssm set $ServiceName Description "Daily EUR/ARS analysis and Telegram notifications"
& $nssm set $ServiceName AppDirectory $Root
& $nssm set $ServiceName AppStdout "$Root\logs\service-stdout.log"
& $nssm set $ServiceName AppStderr "$Root\logs\service-stderr.log"
& $nssm set $ServiceName AppRotateFiles 1
& $nssm set $ServiceName AppRotateBytes 10485760
& $nssm set $ServiceName Start SERVICE_AUTO_START

New-Item -ItemType Directory -Force -Path "$Root\logs" | Out-Null

Write-Host "Starting service..."
& $nssm start $ServiceName
Start-Sleep -Seconds 8

# --- Verify ---
try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 15
    Write-Host "[OK] Agent running: $($health.status)" -ForegroundColor Green
} catch {
    Write-Host "[!] Service started but API not yet ready. Check logs\agent.log" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host " Installation complete!" -ForegroundColor Green
Write-Host ""
Write-Host " Config file:  $configPath"
Write-Host " Logs:         $Root\logs\"
Write-Host " Local API:    http://localhost:8000/docs"
Write-Host ""
Write-Host " Commands:"
Write-Host "   Stop:    nssm stop $ServiceName"
Write-Host "   Start:   nssm start $ServiceName"
Write-Host "   Restart: nssm restart $ServiceName"
Write-Host "   Status:  Get-Service $ServiceName"
Write-Host "========================================" -ForegroundColor Green
