# Autostart the little Amphoreus. Safe to call repeatedly.
#
#   powershell -ExecutionPolicy Bypass -File tools\autostart_world.ps1
#   powershell -ExecutionPolicy Bypass -File tools\autostart_world.ps1 -Force
#
# It asks tools/world_guard.py who owns the world. If an engine or a backfill is
# already writing the chronicle it exits: two writers on one record is how days get
# duplicated. Otherwise it brings Ollama up if needed, then starts the engine with
# --catch-up. Low-power mode is read by the engine on every tick, so nothing here
# needs to know about it.
param([switch]$Force)
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$py = 'D:\Workspace\.venv\Scripts\python.exe'
$log = Join-Path $root 'world_runtime\autostart.log'

function Write-Log([string]$msg) {
    $line = '{0} {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $msg
    Add-Content -Path $log -Value $line -Encoding UTF8
}

# --- 1. who owns the world? ---------------------------------------------------
$owner = ''
try {
    $owner = (& $py (Join-Path $root 'tools\world_guard.py') 2>$null | Select-Object -First 1)
} catch { $owner = '' }
$owner = "$owner".Trim()
if ($owner -and $owner -ne 'free' -and -not $Force) {
    Write-Log ('{0} already owns the world; not starting anything' -f $owner)
    exit 0
}

# --- 2. Ollama ----------------------------------------------------------------
$ollamaUp = $false
try {
    $r = Invoke-WebRequest -Uri 'http://127.0.0.1:11434/api/tags' -UseBasicParsing -TimeoutSec 3
    $ollamaUp = ($r.StatusCode -eq 200)
} catch { $ollamaUp = $false }

if (-not $ollamaUp) {
    Write-Log 'ollama down; starting it'
    $spArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                (Join-Path $root 'tools\start_ollama.ps1'))
    Start-Process -FilePath 'powershell' -ArgumentList $spArgs -WindowStyle Hidden
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 2
        try {
            $r = Invoke-WebRequest -Uri 'http://127.0.0.1:11434/api/tags' -UseBasicParsing -TimeoutSec 2
            if ($r.StatusCode -eq 200) { $ollamaUp = $true; break }
        } catch { }
    }
    Write-Log ('ollama ready: {0}' -f $ollamaUp)
}

# --- 3. the engine ------------------------------------------------------------
$mode = 'unknown'
try {
    $mode = (& $py -c "import sys; sys.path.insert(0, '.'); from src.world import power_mode as p; print('low' if p.is_low_power() else 'full')" 2>$null | Select-Object -First 1)
} catch { $mode = 'unknown' }
Write-Log ('power mode: {0}' -f $mode)

$out = Join-Path $root 'world_runtime\engine_run.log'
$err = Join-Path $root 'world_runtime\engine_err.log'
$engineArgs = @('-m', 'src.world.world_engine', '--interval', '900', '--catch-up')
Start-Process -FilePath $py -ArgumentList $engineArgs -WorkingDirectory $root `
    -WindowStyle Hidden -RedirectStandardOutput $out -RedirectStandardError $err
Write-Log 'engine started: interval 900, catch-up on'
