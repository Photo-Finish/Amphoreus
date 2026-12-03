# Put a Mem shortcut on the Desktop, so the pet can be woken by hand when she is not running.
#
#   powershell -ExecutionPolicy Bypass -File tools\install_desktop_link.ps1
#   powershell -ExecutionPolicy Bypass -File tools\install_desktop_link.ps1 -Remove
#   powershell -ExecutionPolicy Bypass -File tools\install_desktop_link.ps1 -Status
#
# The shortcut runs tools\start_pet.ps1 (which is idempotent: a second Mem exits quietly) with
# the Mem icon written to assets\pet\mem.ico.
param(
    [switch]$Remove,
    [switch]$Status
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$desktop = [Environment]::GetFolderPath('Desktop')
$link = Join-Path $desktop 'Mem - Amphoreus.lnk'
$icon = Join-Path $root 'assets\pet\mem.ico'
$runner = Join-Path $root 'tools\start_pet.ps1'

function Show-Status {
    [pscustomobject]@{
        Shortcut = if (Test-Path $link) { $link } else { '(not installed)' }
        Runner   = $runner
        Icon     = if (Test-Path $icon) { $icon } else { '(missing)' }
    }
}

if ($Status) { Show-Status; exit 0 }
if ($Remove) {
    if (Test-Path $link) { Remove-Item $link -Force; "removed $link" }
    exit 0
}

# the icon is generated from the same art the pet uses
if (-not (Test-Path $icon)) {
    $py = Join-Path (Split-Path $root -Parent) '.venv\Scripts\python.exe'
    if (-not (Test-Path $py)) { $py = 'python.exe' }
    & $py -c "import sys; sys.path.insert(0, r'$root'); from src.desktop import art; art.tray_icon(64).save(r'$icon', sizes=[(16,16),(32,32),(48,48),(64,64)])"
}

$shell = New-Object -ComObject WScript.Shell
$sc = $shell.CreateShortcut($link)
$sc.TargetPath = 'powershell.exe'
$sc.Arguments = '-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $runner + '"'
$sc.WorkingDirectory = $root
$sc.Description = 'Wake Mem, the desktop presence of the little Amphoreus'
if (Test-Path $icon) { $sc.IconLocation = $icon + ',0' }
$sc.WindowStyle = 7
$sc.Save()
"installed Desktop shortcut: $link"
Show-Status
