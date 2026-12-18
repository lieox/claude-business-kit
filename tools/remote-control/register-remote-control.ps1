# Registers Remote Control as a Windows scheduled task that starts at logon and restarts if it stops.
# Run once from Command Prompt inside the tools\remote-control folder:
#   powershell -ExecutionPolicy Bypass -File register-remote-control.ps1 -Folder "C:\Users\<name>\claude" -Name "PC · claude"
param(
    [Parameter(Mandatory=$true)][string]$Folder,
    [string]$Name = "PC · claude",
    [string]$Mode = "default"
)
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$arg = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$here\start-remote-control.ps1`" -Folder `"$Folder`" -Name `"$Name`" -Mode $Mode"
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $arg -WorkingDirectory $Folder
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) `
    -ExecutionTimeLimit (New-TimeSpan -Days 0) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName "ClaudeRemoteControl" -Action $action -Trigger $trigger -Settings $settings -Force
Start-ScheduledTask -TaskName "ClaudeRemoteControl"
Write-Host "Remote Control registered and started for $Folder"
