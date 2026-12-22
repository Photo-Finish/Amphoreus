# Start the little Amphoreus and keep it running.
#   powershell -ExecutionPolicy Bypass -File tools\start_world.ps1
# The in-world calendar follows GMT+8 (src/world/sanctuary_clock.py); a day takes
# 900 s of real time. Starting now goes through autostart_world.ps1: the guard and a
# start lock first, then Ollama if needed, a short lore-gap fill, and the engine as a
# detached process (the command returns; --status shows it).
#   --stop     ask it to stop (marks the rest so the next start can catch up)
#   --status   print the clock, chronicle size and visitor state
param([switch]$Stop, [switch]$Status, [int]$Interval = 900)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$py = 'D:\Workspace\.venv\Scripts\python.exe'
if ($Stop)   { & $py -m src.world.world_engine --stop;   exit $LASTEXITCODE }
if ($Status) { & $py -m src.world.world_engine --status; exit $LASTEXITCODE }
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'autostart_world.ps1')
exit $LASTEXITCODE
