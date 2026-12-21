# Pembagian tugas dan langkah Git, Kelompok 10

Panduan mewajibkan **commit dari semua anggota terlihat** di repositori. Nilai individu diambil dari tanya jawab, jadi setiap anggota harus bisa menjelaskan semua tahap, bukan hanya bagiannya.

## Pembagian tugas

| Anggota | Tahap | Bab laporan | Tugas lain |
|---|---|---|---|
| Bramantyo Pangestu Irawan | 3 (backend) dan 4 (JMeter) | IV dan V | Menyatukan laporan dan slide, pemegang repositori |
| Naufal Rasyid Hakim | 1 (ERD dan skema), 5 (backup dan recovery), dan 3 (frontend) | II, VI, dan 4.3 | Merekam bagian recovery di video |
| M Abdillah Armasetya | 2 (data 1 juta baris), 6 (keamanan), dan 3 (README, Docker, skrip uji) | III, VII, dan 4.6 | Merekam bagian keamanan di video |
| Bersama | 7 (laporan, demo, presentasi) | I dan VIII | Video demo, latihan tanya jawab |

## File yang di-upload tiap anggota

Setiap anggota membaca, menjalankan, dan memeriksa filenya sendiri sebelum commit. Kalau ada yang diperbaiki, buat commit baru dengan pesan yang menjelaskan perubahannya.

| Anggota | File | Baris kode dan teks |
|---|---|---|
| Bramantyo | `backend/`, `jmeter/`, `requirements.txt`, `.gitignore`, `.gitattributes`, `.dockerignore`, `.env.example`, `docs/arsitektur.*`, `docs/bukti/` berawalan `4b`, dokumen ini, laporan akhir | 1.299 |
| Naufal | `database/schema.sql`, `database/my.cnf`, `docs/erd.png`, `docs/TAHAP_1_ERD_DAN_DESAIN.md`, `backup/skrip/`, `frontend/`, `docs/bukti/` berawalan `5` dan `6-` | 1.258 |
| Abdillah | `database/generator/`, `database/siapkan.py`, `database/seed_users.py`, `database/akun_aplikasi.sql`, `database/buat_akun_aplikasi.ps1`, `database/docker_akun.sh`, `database/keamanan.sql`, `database/pasang_keamanan.ps1`, `database/uji_checkout.py`, `database/uji_crud.py`, `keamanan/`, `README.md`, `docker-compose.yml`, `docs/bukti/` berawalan `7-` | 974 |

Jumlah baris tidak termasuk dashboard HTML JMeter (dibuat otomatis), gambar, file pengaturan Git, dan dokumen ini.

## Yang TIDAK boleh di-upload

| File | Alasan |
|---|---|
| `.env` | Berisi kata sandi dan kunci enkripsi. Jangan dikirim lewat grup juga. Setiap anggota membuat `.env` sendiri dari `.env.example` |
| `data/` dan `*.csv` | Data 1 juta baris, dapat dibuat ulang dengan `generate_data.py` |
| `tubes-backup/` | Hasil backup dan dump |
| `.venv/`, `*.log`, `*.jtl` | Dibuat otomatis di laptop masing-masing |

Semuanya sudah tercantum di `.gitignore`, jadi Git melewatinya sendiri. Jangan mengunggah lewat tombol **Upload files** di situs GitHub, karena cara itu tidak memakai `.gitignore`.

## Langkah

Setiap anggota memakai satu zip: `bagian_bramantyo.zip`, `bagian_naufal.zip`, atau `bagian_abdillah.zip`. Jalankan perintah di PowerShell, satu per satu. Ganti `NAMA_AKUN`, nama, dan email. Email harus sama dengan akun GitHub, karena kalau berbeda commit tidak tercatat atas nama kalian.

### 1. Bramantyo: membuat repositori

1. Di GitHub, buat repositori kosong (tanpa README) bernama `tubes-sbd-kelompok-10`. Pilih **Private** dulu.
2. Buka **Settings > Collaborators**, lalu undang akun GitHub Naufal dan Abdillah.
3. Ambil repositori kosong itu ke laptop:

```powershell
cd C:\
git clone https://github.com/NAMA_AKUN/tubes-sbd-kelompok-10.git
cd tubes-sbd-kelompok-10
git config user.name "Nama Lengkap"
git config user.email "email-yang-terdaftar-di-GitHub"
```

4. Ekstrak `bagian_bramantyo.zip` ke `C:\tubes-sbd-kelompok-10`, lalu:

```powershell
git add .gitignore .gitattributes .dockerignore .env.example requirements.txt
git commit -m "Menyiapkan proyek"
git add backend docs/arsitektur.png docs/arsitektur.svg
git commit -m "Tahap 3: backend FastAPI"
git add jmeter "docs/bukti/4b*"
git add -f "jmeter/hasil/*_html/*"
git commit -m "Tahap 4: rencana uji JMeter dan hasilnya"
git add docs/PEMBAGIAN_TUGAS_DAN_GIT.md
git commit -m "Pembagian tugas kelompok"
git branch -M main
git push -u origin main
```

`git add -f` dipakai karena `jmeter/hasil/` ada di `.gitignore`, sedangkan dashboard HTML JMeter adalah bukti Tahap 4 (Lampiran D). Opsi `-f` jangan dipakai untuk file lain.

### 2. Naufal dan Abdillah: commit dari akun sendiri

Tunggu sampai Bramantyo selesai push. Terima undangan lewat email GitHub, lalu di laptop masing-masing:

```powershell
cd C:\
git clone https://github.com/NAMA_AKUN/tubes-sbd-kelompok-10.git
cd tubes-sbd-kelompok-10
git config user.name "Nama Lengkap"
git config user.email "email-yang-terdaftar-di-GitHub"
```

Ekstrak zip bagian kalian ke `C:\tubes-sbd-kelompok-10`. Pelajari isinya, lalu:

Naufal:

```powershell
git add database/schema.sql database/my.cnf docs/erd.png docs/TAHAP_1_ERD_DAN_DESAIN.md
git commit -m "Tahap 1: ERD dan skema basis data"
git add frontend "docs/bukti/5*" "docs/bukti/6-1*"
git commit -m "Tahap 3: frontend"
git add backup/skrip "docs/bukti/6-*"
git commit -m "Tahap 5: skrip backup dan recovery"
git pull --rebase
git push
```

Abdillah:

```powershell
git add database/generator database/siapkan.py database/seed_users.py
git commit -m "Tahap 2: generator data 1 juta baris"
git add README.md docker-compose.yml database/docker_akun.sh database/uji_checkout.py database/uji_crud.py
git commit -m "Tahap 3: README, Docker, dan skrip uji"
git add database keamanan "docs/bukti/7-*"
git commit -m "Tahap 6: role, hak akses, dan keamanan"
git pull --rebase
git push
```

### 3. Bramantyo: menutup

1. Setelah Naufal dan Abdillah selesai push, periksa hasilnya. `shortlog` harus menampilkan tiga nama.

```powershell
cd C:\tubes-sbd-kelompok-10
git pull
git shortlog -sne HEAD
```

2. Isi tautan repositori dan video di laporan (subbab 4.6 dan Lampiran A).
3. Salin laporan akhir (PDF dan Word) dari `C:\folder_std_latihan\docs`, lalu upload:

```powershell
Copy-Item C:\folder_std_latihan\docs\Laporan_Tugas_Besar_SBD_Kelompok10.* docs
git add docs
git commit -m "Tahap 7: laporan akhir"
git push
```

4. Sebelum dikumpulkan, pastikan dosen bisa membuka repositori: ubah menjadi **Public** di Settings, atau undang akun GitHub dosen.
