# FULL BACKUP + 3 salinan (aturan 3-2-1) + rotasi 14 hari.  Jadwal: Minggu 01.00
#   powershell -ExecutionPolicy Bypass -File backup\skrip\backup_full.ps1
param([string]$Database = 'bengkel_latihan', [int]$SimpanHari = 14)
. "$PSScriptRoot\umum.ps1"
trap { Write-Catatan "GAGAL full backup $Database : $_"; exit 1 }

$nama = "full_${Database}_$(Get-Date -Format 'yyyy-MM-dd_HHmm').sql"
$f1 = "$Simpan\salinan1_utama\$nama"
$jam = [Diagnostics.Stopwatch]::StartNew()
# --single-transaction : potret data yang konsisten tanpa mengunci tabel (hot backup)
# --source-data=2      : menulis posisi binlog di awal dump, titik mulai untuk PITR
& "$Bin\mysqldump.exe" @Akun --single-transaction --routines --triggers --source-data=2 `
    --no-tablespaces --default-character-set=utf8mb4 --result-file=$f1 $Database
if ($LASTEXITCODE) { throw "mysqldump keluar dengan kode $LASTEXITCODE" }
$jam.Stop()
if ((Get-Content $f1 -Tail 1) -notmatch '^-- Dump completed') { throw 'dump terpotong (baris "Dump completed" tidak ada)' }

$sidik = (Get-FileHash $f1 -Algorithm SHA256).Hash
foreach ($f in 'salinan2_media_lain', 'salinan3_offsite') {
    Copy-Item $f1 "$Simpan\$f\"
    if ((Get-FileHash "$Simpan\$f\$nama" -Algorithm SHA256).Hash -ne $sidik) { throw "salinan $f berbeda dari aslinya" }
}
Write-Catatan ("OK full {0}: {1:N1} MB, {2:N1} detik, 3 salinan identik (SHA-256 {3}...)" -f $nama, ((Get-Item $f1).Length / 1MB), $jam.Elapsed.TotalSeconds, $sidik.Substring(0, 12))

# Rotasi: hapus backup yang lebih tua dari 14 hari. Hanya berjalan bila full backup hari ini sukses.
$batas = (Get-Date).AddDays(-$SimpanHari)
Get-ChildItem "$Simpan\salinan1_utama", "$Simpan\salinan2_media_lain", "$Simpan\salinan3_offsite", "$Simpan\binlog" -File |
    Where-Object { ($_.Name -like 'full_*.sql' -or $_.Name -like 'binlog.0*') -and $_.LastWriteTime -lt $batas } |
    ForEach-Object { Remove-Item $_.FullName; Write-Catatan "ROTASI hapus $($_.Directory.Name)\$($_.Name)" }
