# Tahap 1 — Desain Database & ERD (Studi Kasus Bengkel)

## 1. Deskripsi Studi Kasus (Lanjutan Group Assignment #1)
Sistem Manajemen Bengkel (**Bengkel SBD**) merupakan pengembangan dari studi kasus Group Assignment #1 (`bengkel.sql` & `db_bengkel.sql`). Sistem ini mengelola data pelanggan, mekanik, katalog layanan servis, stok sparepart, serta pencatatan transaksi servis kendaraan dalam skala besar (minimal 1.000.000 baris transaksi).

**Pengguna utama:**
- **Admin:** mengelola seluruh data master, akun pengguna, hak akses, dan memantau log audit.
- **Operator / Kasir:** mencatat transaksi servis baru (termasuk pemakaian sparepart yang otomatis mengurangi stok), mencari riwayat servis berdasarkan plat nomor/tanggal, serta memperbarui status pembayaran.
- **Manajer:** memantau laporan agregasi (pendapatan bulanan, layanan/mekanik terpopuler) tanpa akses langsung ke data sensitif pelanggan.

**Informasi yang paling sering dibutuhkan:**
1. Pencarian & filter riwayat transaksi servis (berdasarkan plat nomor, tanggal, status pembayaran) dengan paginasi.
2. Pembuatan transaksi servis multi-tabel (mencatat transaksi, detail sparepart, dan mengurangi stok sparepart secara atomik).
3. Laporan agregasi pendapatan bulanan dan top 10 layanan/mekanik.
4. Jejak audit perubahan status pembayaran dan nominal transaksi.

## 2. Diagram ERD (Crow's Foot)

```mermaid
erDiagram
    pelanggan ||--o{ transaksi_servis : "memiliki"
    mekanik ||--o{ transaksi_servis : "menangani"
    layanan ||--o{ transaksi_servis : "digunakan_pada"
    transaksi_servis ||--o{ detail_sparepart : "memuat"
    sparepart ||--o{ detail_sparepart : "dipakai_di"

    pelanggan {
        INT id_pelanggan PK
        VARCHAR nama_pelanggan
        VARCHAR kota
        VARCHAR alamat
        VARCHAR nomor_telepon
        VARBINARY nik_encrypted
        VARCHAR email UK
        DATE tanggal_daftar
    }
    mekanik {
        INT id_mekanik PK
        VARCHAR nama_mekanik
        VARCHAR spesialisasi
        INT pengalaman_tahun
        ENUM status_mekanik
    }
    layanan {
        INT id_layanan PK
        VARCHAR nama_layanan
        ENUM kategori
        DECIMAL harga
        INT durasi_menit
    }
    sparepart {
        INT id_sparepart PK
        VARCHAR kode_part UK
        VARCHAR nama_sparepart
        VARCHAR merek
        DECIMAL harga_satuan
        INT stok
    }
    transaksi_servis {
        BIGINT id_transaksi PK
        INT id_pelanggan FK
        INT id_mekanik FK
        INT id_layanan FK
        VARCHAR plat_nomor
        DATETIME tanggal_transaksi
        DECIMAL total_bayar
        ENUM status_pembayaran
    }
    detail_sparepart {
        BIGINT id_detail PK
        BIGINT id_transaksi FK
        INT id_sparepart FK
        INT qty
        DECIMAL subtotal
    }
    users {
        INT id_user PK
        VARCHAR username UK
        VARCHAR password_hash
        ENUM role
        TINYINT is_active
        DATETIME created_at
    }
    audit_log {
        BIGINT id_log PK
        DATETIME waktu_kejadian
        VARCHAR aktor
        VARCHAR nama_tabel
        ENUM aksi
        VARCHAR id_rekaman
        TEXT detail_perubahan
    }
```

## 3. Target Skala Data (Tahap 2)
| Tabel | Jenis | Target Minimal | Keterangan |
| :--- | :--- | ---: | :--- |
| `pelanggan` | Master | ≥ 3.000 baris | Kolom `nik_encrypted` terenkripsi AES |
| `mekanik` | Master | ≥ 3.000 baris | Spesialisasi & status mekanik |
| `layanan` | Master | ≥ 3.000 baris | Katalog paket servis |
| `sparepart` | Master | ≥ 3.000 baris | `stok >= 0` (uji konsistensi transaksi) |
| `transaksi_servis` | Transaksi Besar | **≥ 1.000.000 baris** | Tabel utama uji indexing & JMeter |
| `detail_sparepart` | Transaksi Lain | ≥ 5.000 baris | Relasi pemakaian sparepart |
| `users` | Auth | 3+ akun | Hash `bcrypt`, multi-role |
| `audit_log` | Audit | Otomatis | Diisi oleh trigger `trg_audit_transaksi_update` |
