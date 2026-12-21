# Jalankan dari folder C:\folder_std_latihan :  .\database\buat_akun_aplikasi.ps1
# Membaca MYSQL_PASSWORD dari .env, lalu menjalankan akun_aplikasi.sql sebagai root.
$root = Split-Path $PSScriptRoot -Parent
$mysql = "C:\laragon\bin\mysql\mysql-8.4.3-winx64\bin\mysql.exe"
$env_ = @{}
Get-Content "$root\.env" | Where-Object { $_ -match '^[A-Z_]+=' } | ForEach-Object { $k, $v = $_ -split '=', 2; $env_[$k] = $v }
$sql = (Get-Content "$PSScriptRoot\akun_aplikasi.sql" -Raw).Replace('__APP_PASSWORD__', $env_['MYSQL_PASSWORD'])
$sql | & $mysql -u root -h $env_['MYSQL_HOST'] -P $env_['MYSQL_PORT']
