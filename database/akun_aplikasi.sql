-- ============================================================================
-- LATIHAN - Langkah 2: Akun khusus aplikasi (least privilege)
-- Panduan: 8.4 no.1 (backend memakai akun aplikasi, bukan root)
--          Tahap 6 no.3 / 8.7 no.3 (akun khusus aplikasi dengan hak minimal)
-- Password TIDAK ditulis di sini. __APP_PASSWORD__ diganti otomatis dari .env
-- oleh database/buat_akun_aplikasi.ps1, jadi file ini aman di-commit.
-- ============================================================================

DROP USER IF EXISTS 'bengkel_latihan_app'@'localhost';
DROP USER IF EXISTS 'bengkel_latihan_app'@'127.0.0.1';

-- Akun hanya boleh login dari mesin ini sendiri (bukan '%' = dari mana saja)
CREATE USER 'bengkel_latihan_app'@'localhost' IDENTIFIED BY '__APP_PASSWORD__';
CREATE USER 'bengkel_latihan_app'@'127.0.0.1' IDENTIFIED BY '__APP_PASSWORD__';

-- Hak minimal per tabel, sesuai fitur yang benar-benar ada di aplikasi.
-- audit_log: tidak ada hak sama sekali. Trigger menulis log dengan hak pembuatnya (definer),
-- jadi aplikasi yang dibobol pun tidak bisa mengubah atau menghapus jejak.
-- Tidak ada DROP, ALTER, CREATE, GRANT OPTION, dan tidak ada akses ke database lain.
GRANT SELECT, INSERT, UPDATE, DELETE ON bengkel_latihan.pelanggan TO 'bengkel_latihan_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON bengkel_latihan.pelanggan TO 'bengkel_latihan_app'@'127.0.0.1';
GRANT SELECT, INSERT, UPDATE, DELETE ON bengkel_latihan.sparepart TO 'bengkel_latihan_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON bengkel_latihan.sparepart TO 'bengkel_latihan_app'@'127.0.0.1';
GRANT SELECT, INSERT ON bengkel_latihan.transaksi_servis TO 'bengkel_latihan_app'@'localhost';
GRANT SELECT, INSERT ON bengkel_latihan.transaksi_servis TO 'bengkel_latihan_app'@'127.0.0.1';
GRANT SELECT, INSERT ON bengkel_latihan.detail_sparepart TO 'bengkel_latihan_app'@'localhost';
GRANT SELECT, INSERT ON bengkel_latihan.detail_sparepart TO 'bengkel_latihan_app'@'127.0.0.1';
GRANT SELECT ON bengkel_latihan.mekanik TO 'bengkel_latihan_app'@'localhost';
GRANT SELECT ON bengkel_latihan.mekanik TO 'bengkel_latihan_app'@'127.0.0.1';
GRANT SELECT ON bengkel_latihan.layanan TO 'bengkel_latihan_app'@'localhost';
GRANT SELECT ON bengkel_latihan.layanan TO 'bengkel_latihan_app'@'127.0.0.1';
-- INSERT/UPDATE users dipakai database/seed_users.py untuk membuat akun login.
GRANT SELECT, INSERT, UPDATE ON bengkel_latihan.users TO 'bengkel_latihan_app'@'localhost';
GRANT SELECT, INSERT, UPDATE ON bengkel_latihan.users TO 'bengkel_latihan_app'@'127.0.0.1';

SHOW GRANTS FOR 'bengkel_latihan_app'@'127.0.0.1';
