# Tubes — Sistem Basis Data & Aplikasi TokoKita

Repositori Tugas Besar (Tubes) yang menyatukan implementasi database, backend API, frontend, skrip backup/PITR, keamanan & RBAC, dokumentasi, serta pengujian beban JMeter.

## Pembagian Tugas & Kontribusi

* **Bramantyo** (`backend/`, `jmeter/`, `docs/PEMBAGIAN_TUGAS_DAN_GIT.md`, `docs/arsitektur.*`, `docs/bukti/4b-*`)
  * Backend API (FastAPI/Python di `backend/app/`, termasuk `auth.py`, `db.py`, `main.py`, `security.py`) dan `Dockerfile`.
  * Rencana & skrip load/stress testing JMeter (`jmeter/rencana.jmx`, `jmeter/uji.ps1`, `jmeter/siapkan_data.py`) beserta laporan HTML (`load_20_html`, `pool10_100_html`, `pool20_100_html`, `pool20_200_html`).
* **Abdillah** (`docker-compose.yml`, `database/akun_aplikasi.sql`, `database/keamanan.sql`, `database/*.ps1`, `database/*.py`, `database/generator/`, `keamanan/demo_sqli/`, `docs/bukti/7-*`)
  * Orkestrasi Docker Compose, akun aplikasi & hardening RBAC/keamanan database, generator/seeder data, skrip uji CRUD & checkout, serta demo SQL Injection.
* **Naufal** (`database/schema.sql`, `database/my.cnf`, `frontend/`, `backup/skrip/`, `docs/TAHAP_1_ERD_DAN_DESAIN.md`, `docs/erd.png`, `docs/bukti/5*` & `6*`)
  * Skema database utama, konfigurasi `my.cnf`, antarmuka web (`frontend/`), skrip backup penuh/binlog/PITR & penjadwalan (`backup/skrip/*.ps1`), serta ERD dan bukti pengujian[cite: 12, 13, 14].

## Struktur Folder Utama

```text
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── backend/
│   ├── Dockerfile
│   └── app/ (main.py, auth.py, db.py, security.py)
├── frontend/
│   ├── index.html
│   ├── css/app.css
│   └── js/ (api.js, app.js, beranda.js, checkout.js, crud.js, laporan.js, transaksi.js, util.js)
├── database/
│   ├── schema.sql
│   ├── my.cnf
│   ├── akun_aplikasi.sql
│   ├── keamanan.sql
│   ├── siapkan.py
│   ├── seed_users.py
│   ├── uji_crud.py
│   ├── uji_checkout.py
│   ├── pasang_keamanan.ps1
│   ├── buat_akun_aplikasi.ps1
│   └── generator/generate_data.py
├── backup/skrip/
│   ├── umum.ps1
│   ├── backup_full.ps1
│   ├── backup_binlog.ps1
│   ├── simulasi_pitr.ps1
│   └── pasang_jadwal.ps1
├── keamanan/demo_sqli/
│   ├── demo.py
│   └── siapkan_demo.sql
├── jmeter/
│   ├── rencana.jmx
│   ├── uji.ps1
│   ├── siapkan_data.py
│   └── hasil/
└── docs/
    ├── TAHAP_1_ERD_DAN_DESAIN.md
    ├── PEMBAGIAN_TUGAS_DAN_GIT.md
    ├── erd.png
    ├── arsitektur.png
    ├── arsitektur.svg
    └── bukti/
```

## Cara Menjalankan (Ringkas)

1. **Konfigurasi environment**
   Salin `.env.example` menjadi `.env` lalu sesuaikan kredensial database dan secret API.
2. **Jalankan layanan (Docker / Lokal)**
   ```powershell
   docker compose up -d
   ```
   Untuk menjalankan backend Python secara lokal (jika tidak memakai container):
   ```powershell
   pip install -r requirements.txt
   uvicorn backend.app.main:app --host 0.0.0.0 --port 8080 --reload
   ```
3. **Inisialisasi database & keamanan**
   Terapkan `database/schema.sql`, lalu jalankan skrip akun/keamanan (`database/akun_aplikasi.sql`, `database/keamanan.sql`, atau `database/pasang_keamanan.ps1`) dan seeder/generator sesuai kebutuhan pengujian.
4. **Backup & PITR**
   Gunakan skrip di `backup/skrip/` (`backup_full.ps1`, `backup_binlog.ps1`, `simulasi_pitr.ps1`, `pasang_jadwal.ps1`)[cite: 14].
5. **Pengujian beban JMeter**
   Lihat panduan di `jmeter/CARA_JALAN.md` dan `jmeter/LINGKUNGAN.md`, lalu jalankan `jmeter/uji.ps1`[cite: 12].

## Catatan

* Perhatikan konflik file jika menggabungkan arsip dari beberapa anggota (misalnya `README.md` pada paket Abdillah dan file di `docs/bukti/`)[cite: 12, 13, 14].
* Jangan commit file `.env` atau kredensial asli ke repository publik.
