# Sistem Manajemen Bengkel

Tugas Besar Sistem Basis Data, Kelompok 10 (IF-05-05).

Aplikasi web untuk mengelola pelanggan, sparepart, dan transaksi servis bengkel, dengan database MySQL berisi 1 juta transaksi.

## Arsitektur

![Diagram arsitektur](docs/arsitektur.png)

| Bagian | Teknologi | Folder |
|---|---|---|
| Frontend | HTML, CSS, JavaScript | `frontend/` |
| Backend | Python 3.13, FastAPI | `backend/` |
| Database | MySQL 8.4 (InnoDB) | `database/` |
| Backup | mysqldump dan binary log | `backup/` |

## Persiapan

Salin template konfigurasi, lalu ganti semua nilai `ganti_...` di `.env`. Pakai huruf dan angka saja. `AES_ENCRYPTION_KEY` harus tepat 32 karakter.

```powershell
Copy-Item .env.example .env
```

File `.env` berisi rahasia dan tidak boleh di-commit.

## Menjalankan dengan Docker (satu perintah)

Perlu Docker Desktop yang sedang menyala.

```powershell
docker compose up --build
```

Perintah ini membuat database, akun aplikasi, 1 juta baris data, dan akun login, lalu menyalakan aplikasi. Pengisian data hanya terjadi sekali, saat database masih kosong. Buka http://127.0.0.1:8000 setelah log menampilkan `Application startup complete`.

| Keperluan | Perintah |
|---|---|
| Berhenti, data tetap ada | `docker compose down` |
| Hapus database dan mulai dari nol | `docker compose down -v` |

MySQL di dalam Docker bisa diakses dari Windows lewat port 3307.

## Menjalankan dengan Laragon (tanpa Docker)

Perlu Python 3.13 dan MySQL 8.4.3 dari Laragon yang sedang menyala. Jalankan semua perintah dari folder proyek.

Sekali saja, saat pertama kali:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$mysql = "C:\laragon\bin\mysql\mysql-8.4.3-winx64\bin\mysql.exe"
cmd /c "$mysql -u root < database\schema.sql"
powershell -ExecutionPolicy Bypass -File database\buat_akun_aplikasi.ps1
& $mysql -u root -e "SET GLOBAL local_infile = 1"
$env:AES_ENCRYPTION_KEY = ((Get-Content .env | Select-String '^AES_ENCRYPTION_KEY=') -split '=', 2)[1]
.\.venv\Scripts\python.exe database\generator\generate_data.py
.\.venv\Scripts\python.exe database\seed_users.py
powershell -ExecutionPolicy Bypass -File database\pasang_keamanan.ps1
```

`generate_data.py` mengosongkan tabel sebelum mengisinya, jadi transaksi yang dibuat lewat aplikasi ikut terhapus.

Setiap kali ingin menyalakan aplikasi:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8000
```

Buka http://127.0.0.1:8000.

## Backup dan recovery

Perlu `database\pasang_keamanan.ps1` sudah dijalankan, karena skrip memakai akun `bengkel_backup`.

| Keperluan | Perintah |
|---|---|
| Full backup, 3 salinan, rotasi 14 hari | `powershell -ExecutionPolicy Bypass -File backup\skrip\backup_full.ps1` |
| Menyalin binary log | `powershell -ExecutionPolicy Bypass -File backup\skrip\backup_binlog.ps1` |
| Memasang jadwal di Task Scheduler | `powershell -ExecutionPolicy Bypass -File backup\skrip\pasang_jadwal.ps1` |
| Simulasi bencana dan PITR | `backup\skrip\simulasi_pitr.ps1 -Langkah siapkan`, lalu `tambah`, `bencana`, `pulihkan`, `verifikasi` |

Hasilnya masuk ke `tubes-backup/`, yang tidak di-commit. Simulasi memakai database `bengkel_simulasi` dan `bengkel_pulih`, bukan `bengkel_latihan`.

## Role MySQL

`database/keamanan.sql` membuat role `r_admin`, `r_operator`, dan `r_manajer`, dengan pengguna `bkl_admin`, `bkl_operator`, dan `bkl_manajer`. Sandinya ada di `.env` (`BKL_..._PASSWORD`).

## Demo SQL Injection

Program di `keamanan/demo_sqli` sengaja rentan. Jalankan hanya di laptop sendiri. Database-nya terpisah dan berisi data palsu.

```powershell
cmd /c "$mysql -u root < keamanan\demo_sqli\siapkan_demo.sql"
$env:DEMO_SQLI = "1"
.\.venv\Scripts\python.exe keamanan\demo_sqli\demo.py
```

Buka http://127.0.0.1:8099/rentan/login dan http://127.0.0.1:8099/aman/login, lalu isi username `admin' -- ` (ada spasi di akhir) dengan sandi apa saja.

## Login

Sandi tiap akun diambil dari `.env`.

| Username | Sandi di `.env` | Hak |
|---|---|---|
| `admin` | `SEED_ADMIN_PASSWORD` | Semua fitur, termasuk hapus data |
| `operator` | `SEED_OPERATOR_PASSWORD` | Cari transaksi, tambah dan ubah data, transaksi baru |
| `manajer` | `SEED_MANAJER_PASSWORD` | Cari transaksi, lihat data, laporan |

## Endpoint utama

| Endpoint | Fungsi |
|---|---|
| `POST /api/login` | Login, mengembalikan token |
| `GET /api/transaksi?q=&status=&dari=&sampai=&page=` | Pencarian, filter, dan paginasi 20 baris |
| `GET /api/laporan/bulanan?tahun=` | Total per bulan dan 10 layanan teratas |
| `POST /api/checkout` | Transaksi servis baru, mengubah 3 tabel sekaligus |
| `/api/pelanggan`, `/api/sparepart` | CRUD |

Daftar lengkap ada di http://127.0.0.1:8000/docs.
