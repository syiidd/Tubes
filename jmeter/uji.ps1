# Satu perintah untuk satu tahap uji (panduan 8.5 C):
#   nyalakan backend, uji non-GUI, matikan backend, buka dashboard.
# Contoh: powershell -ExecutionPolicy Bypass -File C:\folder_std_latihan\jmeter\uji.ps1 -Pengguna 10
param([int]$Pengguna = 10, [int]$Durasi = 120, [int]$Port = 8010, [string]$Nama = "uji_$Pengguna", [switch]$TanpaBuka)

$Jmeter = 'C:\Users\ASUS\Downloads\apache-jmeter-5.6.3\bin\jmeter.bat'
Set-Location (Split-Path $PSScriptRoot)

# Komposisi 70% baca, 20% laporan, 10% tulis
$laporan = [int][math]::Floor($Pengguna * 0.2)
$tulis = [int][math]::Floor($Pengguna * 0.1)
if ($Pengguna -lt 10) { Write-Host 'Minimal 10 pengguna.'; exit 1 }
$baca = $Pengguna - $laporan - $tulis

if (-not (Get-NetTCPConnection -State Listen -LocalPort 3306 -ErrorAction SilentlyContinue)) {
    Write-Host 'BERHENTI: MySQL belum menyala. Buka Laragon, klik Start All, lalu ulangi.'; exit 1
}
if (Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue) {
    Write-Host "BERHENTI: port $Port sedang dipakai program lain. Ulangi dengan tambahan: -Port 8011"; exit 1
}

Write-Host "1/4 Menyalakan backend latihan di port $Port ..."
$backend = Start-Process '.\.venv\Scripts\python.exe' -PassThru -WindowStyle Hidden -ArgumentList `
    '-m', 'uvicorn', 'backend.app.main:app', '--port', $Port, '--log-level', 'warning'
try {
    $siap = $false
    foreach ($i in 1..30) {
        Start-Sleep 1
        try { $siap = (Invoke-RestMethod "http://127.0.0.1:$Port/api/health" -TimeoutSec 2).status -eq 'ok' } catch {}
        if ($siap) { break }
    }
    if (-not $siap) { Write-Host 'BERHENTI: backend gagal menyala. Kirim screenshot jendela ini.'; exit 1 }

    Write-Host "2/4 Menguji $Pengguna pengguna selama $Durasi detik ($baca baca, $laporan laporan, $tulis tulis). Jangan ditutup."
    & $Jmeter -n -t jmeter\rencana.jmx "-Jport=$Port" "-Jbaca=$baca" "-Jlaporan=$laporan" "-Jtulis=$tulis" "-Jdurasi=$Durasi" `
        '-Jsummariser.ignore_transaction_controller_sample_result=false' '-Jjmeter.reportgenerator.overall_granularity=5000' `
        -j jmeter\hasil\$Nama.log -l jmeter\hasil\$Nama.jtl -e -o jmeter\hasil\${Nama}_html -f | Where-Object { $_ -match '^summary|end of run|rror' }
}
finally {
    Write-Host '3/4 Mematikan backend ...'
    # python.exe di .venv memanggil python induk, jadi matikan beserta anaknya
    taskkill /PID $backend.Id /T /F | Out-Null
}

$hasil = "jmeter\hasil\${Nama}_html\index.html"
$s = (Get-Content "jmeter\hasil\${Nama}_html\statistics.json" -Raw | ConvertFrom-Json)
Write-Host "4/4 Hasil (dashboard: $hasil)"
'POST /api/login', 'Cari Transaksi', 'Checkout', 'Laporan Bulanan', 'Total' | ForEach-Object {
    $x = $s.$_
    [pscustomobject]@{ Skenario = $_; Sampel = $x.sampleCount; 'Median ms' = [math]::Round($x.medianResTime)
        'p95 ms' = [math]::Round($x.pct2ResTime); 'p99 ms' = [math]::Round($x.pct3ResTime)
        'Error %' = [math]::Round($x.errorPct, 2); 'Per detik' = [math]::Round($x.throughput, 1) }
} | Format-Table -AutoSize
if (-not $TanpaBuka) { Start-Process $hasil }
