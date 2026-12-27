# Installs Unstuck on this computer like any other app: in the Start menu, on the desktop and in Windows' list of
# installed apps. It is only for your own Windows account, so it needs no administrator.
#
#     pyinstaller local/desktop.spec                                   makes the program in dist\Unstuck
#     powershell -ExecutionPolicy Bypass -File local\install.ps1       installs it, or updates it
#
# Windows runs this same file with -Remove when you uninstall Unstuck. With -Quiet it asks nothing.
param([string]$From = "$PSScriptRoot\..\dist\Unstuck", [switch]$Remove, [switch]$Quiet)
$ErrorActionPreference = "Stop"

$place = Join-Path ([Environment]::GetFolderPath("LocalApplicationData")) "Programs\Unstuck"
$program = Join-Path $place "Unstuck.exe"
$shortcuts = foreach ($folder in "Programs", "Desktop") { Join-Path ([Environment]::GetFolderPath($folder)) "Unstuck.lnk" }
$listed = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Unstuck"
$shell = New-Object -ComObject WScript.Shell

function Remove-Program {
    # A program that is open can't be replaced, so close it first. Only the installed one, not a test copy
    Get-Process Unstuck -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $program } | Stop-Process -Force
    for ($try = 1; Test-Path $program; $try++) {
        try { Remove-Item $place -Recurse -Force }
        catch { if ($try -eq 10) { throw }; Start-Sleep -Milliseconds 500 }  # Windows is still letting go of it
    }
}

if (-not $Remove) {
    if (-not (Test-Path "$From\Unstuck.exe")) { throw "There is no Unstuck.exe in $From. Make it first: pyinstaller local/desktop.spec" }
    Remove-Program
    New-Item (Split-Path $place) -ItemType Directory -Force | Out-Null
    Copy-Item $From $place -Recurse
    Copy-Item $PSCommandPath "$place\install.ps1"  # for uninstalling
    foreach ($file in $shortcuts) {
        $link = $shell.CreateShortcut($file)
        $link.TargetPath, $link.WorkingDirectory, $link.Description = $program, $place, "Tell it a problem, and it gets you started"
        $link.Save()
    }
    $size = (Get-ChildItem $place -Recurse | Measure-Object Length -Sum).Sum / 1KB
    $uninstall = "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$place\install.ps1`" -Remove"
    New-Item $listed -Force | Out-Null
    $facts = @{ DisplayName = "Unstuck"; DisplayVersion = "1.0"; DisplayIcon = $program; InstallLocation = $place
                UninstallString = $uninstall; QuietUninstallString = "$uninstall -Quiet" }
    foreach ($name in $facts.Keys) { Set-ItemProperty $listed $name $facts[$name] }
    foreach ($name in "NoModify", "NoRepair") { Set-ItemProperty $listed $name 1 -Type DWord }
    Set-ItemProperty $listed "EstimatedSize" ([int]$size) -Type DWord
    "Unstuck is installed. You find it in the Start menu and on your desktop."
    exit
}

Set-Location $env:TEMP  # Windows can't delete a folder that we are standing in
foreach ($file in $shortcuts) {
    if ((Test-Path $file) -and $shell.CreateShortcut($file).TargetPath -eq $program) { Remove-Item $file }
}
Remove-Program
if (Test-Path $listed) { Remove-Item $listed -Recurse }
$yours = if ($env:UNSTUCK_FOLDER) { $env:UNSTUCK_FOLDER } else { Join-Path $env:USERPROFILE "Unstuck" }  # as in desktop.py
if (-not $Quiet -and (Test-Path $yours)) {
    Add-Type -AssemblyName System.Windows.Forms
    $answer = [System.Windows.Forms.MessageBox]::Show("Unstuck is removed.`n`nYour key, history and schedule are still in $yours. " +
        "Delete them too?", "Unstuck", "YesNo", "Question", "Button2")
    if ($answer -eq "Yes") {
        # Only what Unstuck made. If you put something else in this folder, it stays
        foreach ($name in "history*.json", "settings.json", "spending.json", ".env", "keys.json", "webview", "window") {
            Remove-Item (Join-Path $yours $name) -Recurse -Force -ErrorAction SilentlyContinue
        }
        if (-not (Get-ChildItem $yours -Force)) { Remove-Item $yours }
    }
}
"Unstuck is removed."
