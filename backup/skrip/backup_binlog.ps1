# BACKUP INCREMENTAL: menyalin binary log yang sudah ditutup.  Jadwal: setiap jam
#   powershell -ExecutionPolicy Bypass -File backup\skrip\backup_binlog.ps1
. "$PSScriptRoot\umum.ps1"
trap { Write-Catatan "GAGAL backup binlog: $_"; exit 1 }

# FLUSH BINARY LOGS menutup file aktif dan membuka file baru, sehingga file lama aman disalin.
& "$Bin\mysql.exe" @Akun -e 'FLUSH BINARY LOGS'
if ($LASTEXITCODE) { throw 'FLUSH BINARY LOGS gagal (apakah MySQL menyala?)' }
$dasar  = & "$Bin\mysql.exe" @Akun -N -r -e 'SELECT @@log_bin_basename'
$daftar = & "$Bin\mysql.exe" @Akun -N -e 'SHOW BINARY LOGS' | ForEach-Object { ($_ -split "`t")[0] }
if ($LASTEXITCODE) { throw 'SHOW BINARY LOGS gagal' }
$folder = Split-Path $dasar

$baru = 0
foreach ($n in $daftar | Select-Object -SkipLast 1) {          # file terakhir masih dipakai MySQL
    $asal = Get-Item "$folder\$n"
    if ($asal.LastWriteTime -lt (Get-Date).AddDays(-14)) { continue }   # di luar masa simpan
    foreach ($f in 'binlog', 'salinan3_offsite') {
        $tujuan = "$Simpan\$f\$n"
        if ((Test-Path $tujuan) -and (Get-Item $tujuan).Length -eq $asal.Length) { continue }
        Copy-Item $asal.FullName $tujuan
        $baru++
    }
}
Write-Catatan "OK binlog: $baru salinan baru, file aktif sekarang $($daftar[-1])"
