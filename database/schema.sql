-- ============================================================================
-- TUGAS BESAR SISTEM BASIS DATA (SBD) - KELOMPOK 10 (IF-05-05)
-- Studi Kasus: Sistem Manajemen Bengkel (Lanjutan Group Assignment #1)
-- DBMS: MySQL 8.4 (Engine InnoDB, utf8mb4)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS bengkel_latihan
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

USE bengkel_latihan;

-- ----------------------------------------------------------------------------
-- 1. TABEL MASTER: pelanggan (Target >= 3.000 baris)
--    Menyimpan kolom sensitif nik_encrypted (AES_ENCRYPT)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pelanggan (
    id_pelanggan    INT AUTO_INCREMENT PRIMARY KEY,
    nama_pelanggan  VARCHAR(100) NOT NULL,
    kota            VARCHAR(50)  NOT NULL,
    alamat          VARCHAR(150) NOT NULL,
    nomor_telepon   VARCHAR(20)  NOT NULL,
    nik_encrypted   VARBINARY(255) NOT NULL,
    email           VARCHAR(120) NOT NULL UNIQUE,
    tanggal_daftar  DATE         NOT NULL,
    INDEX idx_pelanggan_kota (kota)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 2. TABEL MASTER: mekanik (Target >= 3.000 baris)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS mekanik (
    id_mekanik       INT AUTO_INCREMENT PRIMARY KEY,
    nama_mekanik     VARCHAR(100) NOT NULL,
    spesialisasi     VARCHAR(50)  NOT NULL,
    pengalaman_tahun INT          NOT NULL CHECK (pengalaman_tahun >= 0),
    status_mekanik   ENUM('Aktif', 'Cuti', 'Nonaktif') NOT NULL DEFAULT 'Aktif',
    INDEX idx_mekanik_spesialisasi (spesialisasi, status_mekanik)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 3. TABEL MASTER: layanan (Target >= 3.000 baris)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS layanan (
    id_layanan   INT AUTO_INCREMENT PRIMARY KEY,
    nama_layanan VARCHAR(100)  NOT NULL,
    kategori     ENUM('Mekanis', 'Kelistrikan', 'Perawatan Rutin', 'Bodywork & Cat', 'AC') NOT NULL,
    harga        DECIMAL(12,2) NOT NULL CHECK (harga > 0),
    durasi_menit INT           NOT NULL DEFAULT 60 CHECK (durasi_menit > 0),
    INDEX idx_layanan_kategori (kategori)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 4. TABEL MASTER: sparepart (Target >= 3.000 baris)
--    Kolom stok >= 0 untuk pembuktian konsistensi transaksi pasca Stress Test
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sparepart (
    id_sparepart   INT AUTO_INCREMENT PRIMARY KEY,
    kode_part      VARCHAR(30)   NOT NULL UNIQUE,
    nama_sparepart VARCHAR(120)  NOT NULL,
    merek          VARCHAR(60)   NOT NULL,
    harga_satuan   DECIMAL(12,2) NOT NULL CHECK (harga_satuan > 0),
    stok           INT           NOT NULL CHECK (stok >= 0),
    INDEX idx_sparepart_merek (merek)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 5. TABEL TRANSAKSI BESAR: transaksi_servis (Target >= 1.000.000 baris)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS transaksi_servis (
    id_transaksi      BIGINT AUTO_INCREMENT PRIMARY KEY,
    id_pelanggan      INT           NOT NULL,
    id_mekanik        INT           NOT NULL,
    id_layanan        INT           NOT NULL,
    plat_nomor        VARCHAR(15)   NOT NULL,
    tanggal_transaksi DATETIME      NOT NULL,
    total_bayar       DECIMAL(12,2) NOT NULL CHECK (total_bayar >= 0),
    status_pembayaran ENUM('Lunas', 'Pending', 'Batal') NOT NULL DEFAULT 'Pending',
    CONSTRAINT fk_trx_pelanggan FOREIGN KEY (id_pelanggan) REFERENCES pelanggan(id_pelanggan)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_trx_mekanik   FOREIGN KEY (id_mekanik)   REFERENCES mekanik(id_mekanik)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_trx_layanan   FOREIGN KEY (id_layanan)   REFERENCES layanan(id_layanan)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    INDEX idx_trx_tanggal_status (tanggal_transaksi, status_pembayaran),
    INDEX idx_trx_plat_nomor     (plat_nomor),
    -- LATIHAN 4c: untuk ORDER BY tanggal_transaksi DESC, id_transaksi DESC (daftar terbaru tanpa filter)
    INDEX idx_trx_tanggal        (tanggal_transaksi),
    -- LATIHAN 4d: covering index untuk laporan bulanan & top 10 (tanpa membuka baris tabel)
    INDEX idx_trx_laporan        (tanggal_transaksi, status_pembayaran, total_bayar, id_layanan),
    INDEX idx_trx_pelanggan      (id_pelanggan)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 6. TABEL TRANSAKSI DETAIL: detail_sparepart (Target >= 5.000 baris)
--    Dipakai untuk fitur transaksi multi-tabel (kurangi stok + catat detail)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS detail_sparepart (
    id_detail    BIGINT AUTO_INCREMENT PRIMARY KEY,
    id_transaksi BIGINT        NOT NULL,
    id_sparepart INT           NOT NULL,
    qty          INT           NOT NULL CHECK (qty > 0),
    subtotal     DECIMAL(12,2) NOT NULL CHECK (subtotal >= 0),
    CONSTRAINT fk_det_transaksi FOREIGN KEY (id_transaksi) REFERENCES transaksi_servis(id_transaksi)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_det_sparepart FOREIGN KEY (id_sparepart) REFERENCES sparepart(id_sparepart)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    UNIQUE KEY uq_trx_sparepart (id_transaksi, id_sparepart)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 7. TABEL AKUN APLIKASI: users (Login multi-role, password hash bcrypt)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id_user       INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          ENUM('admin', 'operator', 'manajer') NOT NULL,
    is_active     TINYINT(1)   NOT NULL DEFAULT 1,
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 8. TABEL AUDIT: audit_log (Mencatat perubahan data penting via trigger)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audit_log (
    id_log           BIGINT AUTO_INCREMENT PRIMARY KEY,
    waktu_kejadian   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    aktor            VARCHAR(100) NOT NULL,
    nama_tabel       VARCHAR(50)  NOT NULL,
    aksi             ENUM('INSERT', 'UPDATE', 'DELETE') NOT NULL,
    id_rekaman       VARCHAR(50)  NOT NULL,
    detail_perubahan TEXT         NOT NULL,
    INDEX idx_audit_waktu (waktu_kejadian)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- VIEWS (Tahap 6: Menyembunyikan kolom sensitif & ringkasan laporan)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_pelanggan_publik AS
SELECT
    id_pelanggan,
    nama_pelanggan,
    kota,
    alamat,
    nomor_telepon,
    email,
    tanggal_daftar
FROM pelanggan;

CREATE OR REPLACE VIEW v_ringkasan_pendapatan_bulanan AS
SELECT
    YEAR(tanggal_transaksi)  AS tahun,
    MONTH(tanggal_transaksi) AS bulan,
    COUNT(*)                 AS jumlah_transaksi,
    SUM(total_bayar)         AS total_pendapatan
FROM transaksi_servis
WHERE status_pembayaran = 'Lunas'
GROUP BY YEAR(tanggal_transaksi), MONTH(tanggal_transaksi);

-- ----------------------------------------------------------------------------
-- TRIGGER AUDIT (Tahap 6 no.9: siapa, kapan, apa)
-- USER()         = akun yang benar-benar login (pelaku).
-- CURRENT_USER() = di dalam trigger selalu DEFINER (pembuat trigger), jadi JANGAN dipakai untuk pelaku.
-- @app_user      = nama pengguna aplikasi, diisi backend (db.py) karena semua pengguna aplikasi
--                  masuk ke MySQL lewat satu akun yang sama.
-- ----------------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_audit_transaksi_update;
DROP TRIGGER IF EXISTS trg_audit_sparepart_harga;
DROP TRIGGER IF EXISTS trg_audit_pelanggan_hapus;
DELIMITER //
CREATE TRIGGER trg_audit_transaksi_update
AFTER UPDATE ON transaksi_servis
FOR EACH ROW
BEGIN
    IF NEW.status_pembayaran <> OLD.status_pembayaran OR NEW.total_bayar <> OLD.total_bayar THEN
        INSERT INTO audit_log (aktor, nama_tabel, aksi, id_rekaman, detail_perubahan)
        VALUES (
            LEFT(CONCAT(USER(), IFNULL(CONCAT(' (aplikasi: ', @app_user, ')'), '')), 100),
            'transaksi_servis', 'UPDATE', CAST(NEW.id_transaksi AS CHAR),
            CONCAT('status: ', OLD.status_pembayaran, ' -> ', NEW.status_pembayaran,
                   ' | total_bayar: ', OLD.total_bayar, ' -> ', NEW.total_bayar)
        );
    END IF;
END//

-- Hanya harga: perubahan stok karena checkout tidak dicatat di sini (sudah tercatat di detail_sparepart).
CREATE TRIGGER trg_audit_sparepart_harga
AFTER UPDATE ON sparepart
FOR EACH ROW
BEGIN
    IF NEW.harga_satuan <> OLD.harga_satuan THEN
        INSERT INTO audit_log (aktor, nama_tabel, aksi, id_rekaman, detail_perubahan)
        VALUES (
            LEFT(CONCAT(USER(), IFNULL(CONCAT(' (aplikasi: ', @app_user, ')'), '')), 100),
            'sparepart', 'UPDATE', CAST(NEW.id_sparepart AS CHAR),
            CONCAT('harga_satuan: ', OLD.harga_satuan, ' -> ', NEW.harga_satuan)
        );
    END IF;
END//

-- NIK sengaja tidak disalin ke log.
CREATE TRIGGER trg_audit_pelanggan_hapus
AFTER DELETE ON pelanggan
FOR EACH ROW
BEGIN
    INSERT INTO audit_log (aktor, nama_tabel, aksi, id_rekaman, detail_perubahan)
    VALUES (
        LEFT(CONCAT(USER(), IFNULL(CONCAT(' (aplikasi: ', @app_user, ')'), '')), 100),
        'pelanggan', 'DELETE', CAST(OLD.id_pelanggan AS CHAR),
        CONCAT('nama: ', OLD.nama_pelanggan, ' | kota: ', OLD.kota)
    );
END//
DELIMITER ;
