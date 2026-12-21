# Mendaftarkan jadwal di Windows Task Scheduler (cukup sekali).
# Membatalkan:  Unregister-ScheduledTask -TaskPath '\TubesSBD\' -TaskName * -Confirm:$false
$ErrorActionPreference = 'Stop'
# conhost --headless: skrip berjalan tanpa memunculkan jendela
function New-Aksi($skrip) {
    New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\conhost.exe" -Argument "--headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$PSScriptRoot\$skrip`""
}
# StartWhenAvailable: bila laptop mati saat jadwal, backup dijalankan begitu laptop menyala
$atur = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 1)
$mingguan = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At '01:00'
$perJam = New-ScheduledTaskTrigger -Once -At (Get-Date).Date -RepetitionInterval (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskPath '\TubesSBD\' -TaskName 'Backup Full Mingguan' -Action (New-Aksi 'backup_full.ps1') -Trigger $mingguan -Settings $atur -Force | Out-Null
Register-ScheduledTask -TaskPath '\TubesSBD\' -TaskName 'Backup Binlog Per Jam' -Action (New-Aksi 'backup_binlog.ps1') -Trigger $perJam -Settings $atur -Force | Out-Null
Get-ScheduledTask -TaskPath '\TubesSBD\' | ForEach-Object {
    $i = $_ | Get-ScheduledTaskInfo
    [pscustomobject]@{ Nama = $_.TaskName; Status = $_.State; Berikutnya = $i.NextRunTime }
} | Format-Table -AutoSize
