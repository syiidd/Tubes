# Dipakai bersama oleh backup_full.ps1, backup_binlog.ps1, dan simulasi_pitr.ps1
$ErrorActionPreference = 'Stop'
$Proyek = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$Bin    = 'C:\laragon\bin\mysql\mysql-8.4.3-winx64\bin'
$Simpan = "$Proyek\tubes-backup"
foreach ($f in 'salinan1_utama', 'salinan2_media_lain', 'salinan3_offsite', 'binlog', 'simulasi') {
    New-Item -ItemType Directory -Force "$Simpan\$f" | Out-Null
}
$Cfg = @{}
Get-Content "$Proyek\.env" | Where-Object { $_ -match '^[A-Z_]+=' } | ForEach-Object { $k, $v = $_ -split '=', 2; $Cfg[$k] = $v }
# Kata sandi lewat environment variable proses ini, supaya tidak terlihat di daftar proses atau log.
$env:MYSQL_PWD = $Cfg['BACKUP_PASSWORD']
$Akun = @('-u', 'bengkel_backup', '-h', 'localhost', '-P', $Cfg['MYSQL_PORT'])

function Write-Catatan($teks) {
    $baris = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $teks"
    Write-Output $baris
    Add-Content "$Simpan\backup.log" $baris -Encoding utf8
}
