# Install / inspect / remove the autoboot for the little Amphoreus.
#
#   powershell -ExecutionPolicy Bypass -File tools\install_autostart.ps1            # logon, no admin (Startup folder)
#   powershell -ExecutionPolicy Bypass -File tools\install_autostart.ps1 -Status
#   powershell -ExecutionPolicy Bypass -File tools\install_autostart.ps1 -Uninstall
#   powershell -ExecutionPolicy Bypass -File tools\install_autostart.ps1 -Task       # scheduled task (needs admin)
#   powershell -ExecutionPolicy Bypass -File tools\install_autostart.ps1 -AtStartup # before login (needs admin)
#
# The default route is the per-user Startup folder: it needs no elevation and starts at
# logon through a tiny hidden VBScript, so no console flashes. The scheduled-task routes
# are there for machines that need boot-time start or restart-on-failure.
param(
    [switch]$Status,
    [switch]$Uninstall,
    [switch]$Task,
    [switch]$AtStartup,
    [string]$TaskName = 'Amphoreus World'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$runner = Join-Path $root 'tools\autostart_world.ps1'
$startupDir = [Environment]::GetFolderPath('Startup')
$vbsPath = Join-Path $startupDir 'Amphoreus World.vbs'

function Show-Status {
    $hasVbs = Test-Path $vbsPath
    $t = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    [pscustomobject]@{
        StartupShortcut = if ($hasVbs) { $vbsPath } else { '(not installed)' }
        ScheduledTask   = if ($t) { "$($t.State)  [$($t.Triggers.CimClass.CimClassName -join ',')]" } else { '(not installed)' }
        Runner          = $runner
    } | Format-List
}

if ($Status) { Show-Status; exit 0 }

if ($Uninstall) {
    if (Test-Path $vbsPath) { Remove-Item $vbsPath -Force; "removed $vbsPath" }
    $t = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($t) {
        try { Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false; "removed task '$TaskName'" }
        catch { "could not remove task '$TaskName' (needs admin): $($_.Exception.Message)" }
    }
    Show-Status
    exit 0
}

if (-not (Test-Path $runner)) { throw "missing $runner" }

$isAdmin = ([Security.Principal.WindowsPrincipal] `
    [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
        [Security.Principal.WindowsBuiltInRole]::Administrator)

if ($Task -or $AtStartup) {
    if (-not $isAdmin) {
        Write-Host "The scheduled-task routes need an administrator. Options:" -ForegroundColor Yellow
        Write-Host "  * no admin:      tools\install_autostart.ps1            (Startup folder, at logon)" -ForegroundColor Yellow
        Write-Host "  * or re-run this script in an elevated shell for -Task / -AtStartup" -ForegroundColor Yellow
        exit 1
    }
    $action = New-ScheduledTaskAction -Execute 'powershell.exe' `
        -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}"' -f $runner)
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit ([TimeSpan]::Zero) `
        -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5)
    if ($AtStartup) {
        $trigger = New-ScheduledTaskTrigger -AtStartup
        $principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
        Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger `
            -Settings $settings -Principal $principal -Force | Out-Null
        "installed '$TaskName' at STARTUP (SYSTEM)"
    } else {
        $trigger = New-ScheduledTaskTrigger -AtLogOn
        Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger `
            -Settings $settings -Force | Out-Null
        "installed '$TaskName' at LOGON (scheduled task)"
    }
    Show-Status
    exit 0
}

# Default: per-user Startup folder, no elevation, no console window.
$petRunner = Join-Path $root 'tools\start_pet.ps1'
$vbs = @"
' Start the little Amphoreus and Mem at logon without a console window.
Set sh = CreateObject("WScript.Shell")
sh.Run "powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File ""$runner""", 0, False
If CreateObject("Scripting.FileSystemObject").FileExists("$petRunner") Then
    sh.Run "powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File ""$petRunner""", 0, False
End If
"@
New-Item -ItemType Directory -Force -Path $startupDir | Out-Null
Set-Content -Path $vbsPath -Value $vbs -Encoding ASCII
"installed Startup shortcut: $vbsPath"
Write-Host ""
Write-Host "It starts at your next logon. Run it now:  tools\autostart_world.ps1"
Write-Host "Check it:                                  tools\install_autostart.ps1 -Status"
Write-Host "Remove it:                                 tools\install_autostart.ps1 -Uninstall"
