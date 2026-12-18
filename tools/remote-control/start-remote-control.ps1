# Windows runner, started by the scheduled task from register-remote-control.ps1.
# Keeps `claude remote-control` serving one folder and answers the one-time enable prompt.
param(
    [string]$Folder = "$env:USERPROFILE\claude",
    [string]$Name = "PC · claude",
    [string]$Mode = "default"
)
$claude = "$env:USERPROFILE\.local\bin\claude.exe"
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $claude
$psi.Arguments = "remote-control --name `"$Name`" --permission-mode $Mode --capacity 3"
$psi.WorkingDirectory = $Folder
$psi.UseShellExecute = $false
$psi.RedirectStandardInput = $true
$p = [System.Diagnostics.Process]::Start($psi)
$p.StandardInput.WriteLine("y")
$p.WaitForExit()
exit $p.ExitCode
