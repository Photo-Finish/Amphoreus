# Launch Mem, the desktop presence for the world, without a console window.
#
#   powershell -ExecutionPolicy Bypass -File tools\start_pet.ps1
#   powershell -ExecutionPolicy Bypass -File tools\start_pet.ps1 -Status
#
# The pet is a single process: if `world_runtime\pet.pid` names a live process it exits
# instead of starting a second Mem (two pets would fight over the tray icon and the
# supervisor, exactly like two engines fighting over the chronicle).
param(
    [switch]$Status
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$pidFile = Join-Path $root 'world_runtime\pet.pid'
Set-Location $root

function Get-Alive([int]$id) {
    if ($id -le 0) { return $false }
    $p = Get-Process -Id $id -ErrorAction SilentlyContinue
    return [bool]$p
}

if ($Status) {
    $id = 0
    if (Test-Path $pidFile) { try { $id = [int](Get-Content $pidFile -First 1) } catch {} }
    if (Get-Alive $id) { "pet running (pid $id)"; exit 0 }
    "pet not running"
    exit 1
}

$id = 0
if (Test-Path $pidFile) { try { $id = [int](Get-Content $pidFile -First 1) } catch {} }
if (Get-Alive $id) { "pet already running (pid $id)"; exit 0 }

$pythonw = Join-Path (Split-Path $root -Parent) '.venv\Scripts\pythonw.exe'
if (-not (Test-Path $pythonw)) { $pythonw = Join-Path $root '.venv\Scripts\pythonw.exe' }
if (-not (Test-Path $pythonw)) { $pythonw = 'pythonw.exe' }

$log = Join-Path $root 'world_runtime\pet_run.log'
$err = Join-Path $root 'world_runtime\pet_err.log'
$p = Start-Process -FilePath $pythonw `
    -ArgumentList @('-m', 'src.desktop.app') `
    -WorkingDirectory $root -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput $log -RedirectStandardError $err
Start-Sleep -Milliseconds 800
if ($p.HasExited) {
    "pet failed to start (exit $($p.ExitCode)); see world_runtime\pet_err.log"
    exit 1
}
Set-Content -Path $pidFile -Value $p.Id -Encoding ASCII
"pet started (pid $($p.Id))"
