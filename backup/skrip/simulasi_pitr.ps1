# SIMULASI BENCANA + PITR (Tahap 5 no.3-6). TIDAK menyentuh bengkel_latihan selain membaca dump-nya.
#   bengkel_simulasi = salinan yang "terkena bencana";  bengkel_pulih = tempat pemulihan
#   powershell -ExecutionPolicy Bypass -File backup\skrip\simulasi_pitr.ps1 -Langkah siapkan|tambah|bencana|pulihkan|verifikasi
param([Parameter(Mandatory)][ValidateSet('siapkan', 'tambah', 'bencana', 'pulihkan', 'verifikasi')][string]$Langkah)
. "$PSScriptRoot\umum.ps1"
$sim = "$Simpan\simulasi"
$my = "$Bin\mysql.exe"
$RootAkun = @('-u', 'root', '-h', 'localhost', '-P', $Cfg['MYSQL_PORT'])
$Tabel = 'audit_log', 'detail_sparepart', 'layanan', 'mekanik', 'pelanggan', 'sparepart', 'transaksi_servis', 'users'

function Sql([string]$q) {          # root lokal (Laragon tanpa sandi), dipakai hanya untuk simulasi
    $lama = $env:MYSQL_PWD; $env:MYSQL_PWD = $null
    try { $o = & $my @RootAkun --default-character-set=utf8mb4 -N -e $q; if ($LASTEXITCODE) { throw "SQL gagal: $q" }; $o }
    finally { $env:MYSQL_PWD = $lama }
}
function Jalankan([string]$cmd) {   # lewat cmd.exe: pipa dan < di PowerShell 5.1 merusak data biner
    $lama = $env:MYSQL_PWD; $env:MYSQL_PWD = $null
    try { Write-Output "> $cmd"; cmd /c "set `"PATH=$Bin;%PATH%`" && $cmd"; if ($LASTEXITCODE) { throw 'perintah gagal' } }
    finally { $env:MYSQL_PWD = $lama }
}
function Potret([string]$db) {      # jumlah baris + CHECKSUM tiap tabel
    $n = ($Tabel | ForEach-Object { "SELECT '$_', COUNT(*) FROM $db.$_" }) -join ' UNION ALL '
    $hitung = @{}; Sql $n | ForEach-Object { $k, $v = $_ -split "`t"; $hitung[$k] = $v }
    Sql ('CHECKSUM TABLE ' + (($Tabel | ForEach-Object { "$db.$_" }) -join ', ')) | ForEach-Object {
        $k, $v = $_ -split "`t"; $k = ($k -split '\.')[1]
        [pscustomobject]@{ tabel = $k; baris = $hitung[$k]; checksum = $v }
    }
}

switch ($Langkah) {
    'siapkan' {     # salin data ke bengkel_simulasi, lalu full backup dari database itu
        $dump = Get-ChildItem "$Simpan\salinan1_utama\full_bengkel_latihan_*.sql" | Sort-Object Name | Select-Object -Last 1
        Sql 'DROP DATABASE IF EXISTS bengkel_simulasi; CREATE DATABASE bengkel_simulasi CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci'
        Sql "GRANT SELECT, SHOW VIEW, TRIGGER, EVENT ON bengkel_simulasi.* TO 'bengkel_backup'@'localhost'"
        Jalankan "mysql -u root --default-character-set=utf8mb4 bengkel_simulasi < `"$($dump.FullName)`""
        & "$PSScriptRoot\backup_full.ps1" -Database bengkel_simulasi
    }
    'tambah' {      # 500 transaksi baru SETELAH full backup, hanya tercatat di binlog
        Sql @'
USE bengkel_simulasi;
SET @awal = (SELECT MAX(id_transaksi) FROM transaksi_servis);
START TRANSACTION;
INSERT INTO transaksi_servis (id_pelanggan, id_mekanik, id_layanan, plat_nomor, tanggal_transaksi, total_bayar, status_pembayaran)
  SELECT p.id_pelanggan, 1 + MOD(p.id_pelanggan, 3500), l.id_layanan, CONCAT('L ', 1000 + p.id_pelanggan, ' SIM'), NOW(), l.harga, 'Lunas'
  FROM (SELECT id_pelanggan FROM pelanggan ORDER BY id_pelanggan LIMIT 500) p JOIN layanan l ON l.id_layanan = p.id_pelanggan;
INSERT INTO detail_sparepart (id_transaksi, id_sparepart, qty, subtotal)
  SELECT t.id_transaksi, s.id_sparepart, 1, s.harga_satuan FROM transaksi_servis t JOIN sparepart s ON s.id_sparepart = 1 + MOD(t.id_transaksi, 3000)
  WHERE t.id_transaksi > @awal;
COMMIT;
'@
        Write-Output 'Ditambahkan 500 transaksi baru beserta detailnya. Keadaan SEBELUM bencana:'
        $p = Potret 'bengkel_simulasi'; $p | ConvertTo-Json | Set-Content "$sim\sebelum.json" -Encoding utf8
        $p | Format-Table -AutoSize
    }
    'bencana' {
        $w = Sql 'SELECT NOW(6)'; $w | Set-Content "$sim\waktu_bencana.txt"
        Write-Output "Waktu bencana: $w"; Write-Output 'mysql> DROP TABLE bengkel_simulasi.detail_sparepart;'
        Sql 'DROP TABLE bengkel_simulasi.detail_sparepart'
        try { Sql 'SELECT COUNT(*) FROM bengkel_simulasi.detail_sparepart' } catch { Write-Output 'Tabel detail_sparepart sudah hilang.' }
        # amankan binlog sesudah kejadian
        & "$PSScriptRoot\backup_binlog.ps1"
    }
    'pulihkan' {
        $dump = Get-ChildItem "$Simpan\salinan1_utama\full_bengkel_simulasi_*.sql" | Sort-Object Name | Select-Object -Last 1
        $cm = Get-Content $dump.FullName -TotalCount 60 | Select-String "SOURCE_LOG_FILE='([^']+)', SOURCE_LOG_POS=(\d+)"
        $file, $mulai = $cm.Matches[0].Groups[1].Value, $cm.Matches[0].Groups[2].Value
        Write-Output "Titik mulai (dari --source-data=2): $file posisi $mulai"
        # cari posisi DROP TABLE di semua binlog sejak file awal
        $log = Get-ChildItem "$Simpan\binlog\binlog.*" | Where-Object Name -ge $file | Sort-Object Name
        $stopFile = $null
        foreach ($l in $log) {
            $ev = Sql "SHOW BINLOG EVENTS IN '$($l.Name)'" | Select-String 'DROP TABLE.*detail_sparepart' | Select-Object -Last 1
            if ($ev) { $stopFile = $l; $k = "$ev" -split "`t"
                # peristiwa Anonymous_Gtid tepat sebelum DROP: berhenti di situ
                $semua = Sql "SHOW BINLOG EVENTS IN '$($l.Name)'"; $i = [array]::IndexOf($semua, "$ev")
                $stop = ($semua[$i - 1] -split "`t")[1]; $posDrop = $k[1]; break }
        }
        if (-not $stopFile) { throw 'DROP TABLE tidak ditemukan di binlog' }
        Write-Output "DROP TABLE ada di $($stopFile.Name) posisi $posDrop, berhenti di posisi $stop (akhir transaksi terakhir yang sah)"
        $berkas = ($log | Where-Object Name -le $stopFile.Name | ForEach-Object { "`"$($_.FullName)`"" }) -join ' '
        Sql 'DROP DATABASE IF EXISTS bengkel_pulih; CREATE DATABASE bengkel_pulih CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci'
        $t = [Diagnostics.Stopwatch]::StartNew()
        Jalankan "mysql -u root --default-character-set=utf8mb4 bengkel_pulih < `"$($dump.FullName)`""
        $a = $t.Elapsed.TotalSeconds
        # --rewrite-db: arahkan perubahan bengkel_simulasi ke bengkel_pulih; --database: abaikan database lain
        Jalankan "mysqlbinlog --rewrite-db=`"bengkel_simulasi->bengkel_pulih`" --database=bengkel_pulih --start-position=$mulai --stop-position=$stop $berkas | mysql -u root --binary-mode"
        $b = $t.Elapsed.TotalSeconds
        $h = "RTO aktual: restore full {0:N1} detik + PITR {1:N1} detik = {2:N1} detik (target 30 menit)" -f $a, ($b - $a), $b
        Write-Catatan $h; $h | Set-Content "$sim\rto.txt" -Encoding utf8
    }
    'verifikasi' {
        $lama = Get-Content "$sim\sebelum.json" -Raw | ConvertFrom-Json
        $kini = Potret 'bengkel_pulih'; $kini | ConvertTo-Json | Set-Content "$sim\sesudah.json" -Encoding utf8
        $hasil = foreach ($r in $lama) { $k = $kini | Where-Object tabel -eq $r.tabel
            [pscustomobject]@{ Tabel = $r.tabel; 'Baris sebelum' = $r.baris; 'Baris pulih' = $k.baris; 'Checksum sebelum' = $r.checksum; 'Checksum pulih' = $k.checksum
                Sama = if ($r.baris -eq $k.baris -and $r.checksum -eq $k.checksum) { 'YA' } else { 'TIDAK' } } }
        $hasil | Format-Table -AutoSize
        if ($hasil.Sama -contains 'TIDAK') { throw 'Hasil pemulihan TIDAK sama' }
        Write-Catatan 'OK verifikasi: jumlah baris dan checksum 8 tabel sama dengan sebelum bencana'
    }
}
