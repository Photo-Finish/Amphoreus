# Low-power switch for the little Amphoreus.
#   powershell -ExecutionPolicy Bypass -File tools\low_power.ps1 -Status
#   powershell -ExecutionPolicy Bypass -File tools\low_power.ps1 -On      # force low power
#   powershell -ExecutionPolicy Bypass -File tools\low_power.ps1 -Off     # force full power
#   powershell -ExecutionPolicy Bypass -File tools\low_power.ps1 -AutoOn  # engage on battery
#   powershell -ExecutionPolicy Bypass -File tools\low_power.ps1 -AutoOff # ignore battery
#
# In low-power mode the world still lives its calendar (weather, hearths, streets) but
# stops calling the model for the Keeper's day, night choices and encounters. The engine
# reads the switch on every tick, so a toggle takes effect without a restart.
param(
    [switch]$On,
    [switch]$Off,
    [switch]$Status,
    [switch]$AutoOn,
    [switch]$AutoOff
)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$py = 'D:\Workspace\.venv\Scripts\python.exe'

function Show-Status {
    & $py -c "import sys, json; sys.path.insert(0, '.'); from src.world import power_mode as p; s = p.status(); print(json.dumps(s, indent=1))"
}

if ($On)      { & $py -c "import sys; sys.path.insert(0, '.'); from src.world import power_mode as p; p.set_low_power(True); print('low power: ON')" }
if ($Off)     { & $py -c "import sys; sys.path.insert(0, '.'); from src.world import power_mode as p; p.set_low_power(False); print('low power: OFF')" }
if ($AutoOn)  { & $py -c "import sys; sys.path.insert(0, '.'); from src.world import power_mode as p; p.set_auto_on_battery(True); print('auto-on-battery: ON')" }
if ($AutoOff) { & $py -c "import sys; sys.path.insert(0, '.'); from src.world import power_mode as p; p.set_auto_on_battery(False); print('auto-on-battery: OFF')" }

# status is shown when asked, or when no switch was given at all
if ($Status -or -not ($On -or $Off -or $AutoOn -or $AutoOff)) { Show-Status }
