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

# --- 0. one start at a time ---------------------------------------------------
# The Startup VBS launches this script and Mem's supervisor may also ask to start the
# world; both could pass the ownership check before either engine writes its pid. A lock
# file serialises them (a stale lock older than two minutes is ignored).
$lockPath = Join-Path $root 'world_runtime\start.lock'
$lockOk = $false
for ($i = 0; $i -lt 40 -and -not $lockOk; $i++) {
    try {
        $fs = [System.IO.File]::Open($lockPath, 'CreateNew', 'Write', 'None')
        $fs.Close()
        $lockOk = $true
    } catch {
        if (Test-Path $lockPath) {
            $age = (Get-Date) - (Get-Item $lockPath).LastWriteTime
            if ($age.TotalSeconds -gt 120) {
                Remove-Item $lockPath -Force -ErrorAction SilentlyContinue
                continue
            }
        }
        Start-Sleep -Milliseconds 500
    }
}
function Remove-StartLock {
    try { Remove-Item $lockPath -Force -ErrorAction SilentlyContinue } catch { }
}
if (-not $lockOk) {
    Write-Log 'another start is already running; skipping'
    exit 0
}

# --- 1. who owns the world? ---------------------------------------------------
$owner = ''
try {
    $owner = (& $py (Join-Path $root 'tools\world_guard.py') 2>$null | Select-Object -First 1)
} catch { $owner = '' }
$owner = "$owner".Trim()
if ($owner -and $owner -ne 'free' -and -not $Force) {
    Write-Log ('{0} already owns the world; not starting anything' -f $owner)
    Remove-StartLock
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

# --- 2b. lore gap: the Heirs' lives and the anecdotes -------------------------
# Fill a short gap before the engine takes the chronicle; a long gap is left to the
# engine's own --catch-up (which walks days at startup) instead of blocking boot for hours.
$gapTool = Join-Path $root 'tools\lore_gap.py'
if (Test-Path $gapTool) {
    try {
        $gapJson = (& $py $gapTool --json 2>$null) | ConvertFrom-Json
        $missing = [int]$gapJson.missing_days
        Write-Log ('lore gap: missing_days={0} missing_anecdotes={1}' -f $missing, $gapJson.missing_anecdote_days)
        if ($missing -gt 0 -and $missing -le 3) {
            Write-Log ('filling {0} missed day(s) before the engine starts' -f $missing)
            & $py $gapTool --fill *>> (Join-Path $root 'world_runtime\lore_gap.log')
            Write-Log ('lore fill exit: {0}' -f $LASTEXITCODE)
        } elseif ($missing -gt 3) {
            Write-Log ('{0} days behind: leaving the gap to the engine --catch-up' -f $missing)
        }
    } catch {
        Write-Log ('lore gap check failed: {0}' -f $_.Exception.Message)
    }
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
Write-Output 'engine start requested'
Remove-StartLock
