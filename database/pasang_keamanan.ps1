# Jalankan dari folder proyek:  powershell -ExecutionPolicy Bypass -File database\pasang_keamanan.ps1
# Mengganti __X_PASSWORD__ di keamanan.sql dengan nilai dari .env, lalu menjalankannya sebagai root.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$mysql = "C:\laragon\bin\mysql\mysql-8.4.3-winx64\bin\mysql.exe"
$cfg = @{}
Get-Content "$root\.env" | Where-Object { $_ -match '^[A-Z_]+=' } | ForEach-Object { $k, $v = $_ -split '=', 2; $cfg[$k] = $v }
$sql = Get-Content "$PSScriptRoot\keamanan.sql" -Raw
foreach ($k in 'BKL_ADMIN_PASSWORD', 'BKL_OPERATOR_PASSWORD', 'BKL_MANAJER_PASSWORD', 'BACKUP_PASSWORD') {
    if (-not $cfg[$k]) { throw "$k belum diisi di .env" }
    $sql = $sql.Replace("__${k}__", $cfg[$k])
}
$sql | & $mysql -u root -h localhost -P $cfg['MYSQL_PORT']
if ($LASTEXITCODE) { throw 'Gagal memasang role dan akun' }
'Role, hak akses, dan akun berhasil dipasang'
