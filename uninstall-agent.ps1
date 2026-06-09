#Requires -RunAsAdministrator
$Root = $PSScriptRoot
$ServiceName = "ArgentinaFXAgent"
$nssm = "$Root\.tools\nssm\nssm.exe"

if (Test-Path $nssm) {
    & $nssm stop $ServiceName 2>$null
    & $nssm remove $ServiceName confirm
    Write-Host "Service $ServiceName removed."
} else {
    sc.exe delete $ServiceName 2>$null
    Write-Host "Service removed (if it existed)."
}

$pgBin = "$Root\.tools\postgres\pgsql\bin\pg_ctl.exe"
if (Test-Path $pgBin) {
    & $pgBin -D "$Root\.tools\pgdata" stop 2>$null
    Write-Host "PostgreSQL stopped."
}

Write-Host "Uninstall complete. Data in .tools\pgdata preserved."
