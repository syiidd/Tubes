-- ============================================================================
-- TAHAP 6: RBAC (Role-Based Access Control). Dijalankan oleh database/pasang_keamanan.ps1
-- Urutan: CREATE ROLE -> GRANT hak ke role -> CREATE USER -> GRANT role ke user
-- Kata sandi (__..._PASSWORD__) diganti otomatis dari .env, jadi file ini aman di-commit.
-- ============================================================================
DROP ROLE IF EXISTS 'r_admin', 'r_operator', 'r_manajer';
CREATE ROLE 'r_admin', 'r_operator', 'r_manajer';

-- ---- r_admin: mengelola data master, akun login, dan membaca log ----
GRANT SELECT, INSERT, UPDATE, DELETE ON bengkel_latihan.pelanggan        TO 'r_admin';                    -- 1
GRANT SELECT, INSERT, UPDATE, DELETE ON bengkel_latihan.sparepart        TO 'r_admin' WITH GRANT OPTION;  -- 2
GRANT SELECT, INSERT, UPDATE         ON bengkel_latihan.mekanik          TO 'r_admin';                    -- 3
GRANT SELECT, INSERT, UPDATE         ON bengkel_latihan.layanan          TO 'r_admin';                    -- 4
GRANT SELECT, INSERT, UPDATE         ON bengkel_latihan.transaksi_servis TO 'r_admin';                    -- 5
GRANT SELECT (id_user, username, role, is_active, created_at), UPDATE (role, is_active)
                                     ON bengkel_latihan.users            TO 'r_admin';                    -- 6 (kolom)
GRANT SELECT                         ON bengkel_latihan.audit_log        TO 'r_admin';                    -- 7

-- ---- r_operator: melayani transaksi harian ----
GRANT SELECT, INSERT             ON bengkel_latihan.transaksi_servis   TO 'r_operator';                   -- 8
GRANT UPDATE (status_pembayaran) ON bengkel_latihan.transaksi_servis   TO 'r_operator';                   -- 9 (kolom)
GRANT SELECT, INSERT             ON bengkel_latihan.detail_sparepart   TO 'r_operator';                   -- 10
GRANT SELECT                     ON bengkel_latihan.sparepart          TO 'r_operator';                   -- 11
GRANT UPDATE (stok)              ON bengkel_latihan.sparepart          TO 'r_operator';                   -- 12 (kolom)
GRANT SELECT                     ON bengkel_latihan.v_pelanggan_publik TO 'r_operator';                   -- 13 (view)
GRANT SELECT                     ON bengkel_latihan.layanan            TO 'r_operator';                   -- 14
GRANT SELECT                     ON bengkel_latihan.mekanik            TO 'r_operator';                   -- 15

-- ---- r_manajer: hanya membaca ringkasan dan log ----
GRANT SELECT ON bengkel_latihan.v_ringkasan_pendapatan_bulanan TO 'r_manajer';                            -- 16 (view)
GRANT SELECT ON bengkel_latihan.layanan                        TO 'r_manajer';                            -- 17
GRANT SELECT ON bengkel_latihan.audit_log                      TO 'r_manajer';                            -- 18

-- ---- User: satu orang satu akun, haknya datang dari role ----
DROP USER IF EXISTS 'bkl_admin'@'localhost', 'bkl_operator'@'localhost', 'bkl_manajer'@'localhost';
CREATE USER 'bkl_admin'@'localhost'    IDENTIFIED BY '__BKL_ADMIN_PASSWORD__';
CREATE USER 'bkl_operator'@'localhost' IDENTIFIED BY '__BKL_OPERATOR_PASSWORD__';
CREATE USER 'bkl_manajer'@'localhost'  IDENTIFIED BY '__BKL_MANAJER_PASSWORD__';
GRANT 'r_admin'    TO 'bkl_admin'@'localhost';
GRANT 'r_operator' TO 'bkl_operator'@'localhost';
GRANT 'r_manajer'  TO 'bkl_manajer'@'localhost';
-- Tanpa DEFAULT ROLE, role sudah dimiliki tetapi belum aktif saat login.
SET DEFAULT ROLE ALL TO 'bkl_admin'@'localhost', 'bkl_operator'@'localhost', 'bkl_manajer'@'localhost';

-- ---- Akun backup (Tahap 5): hanya membaca data dan mengelola binary log ----
DROP USER IF EXISTS 'bengkel_backup'@'localhost';
CREATE USER 'bengkel_backup'@'localhost' IDENTIFIED BY '__BACKUP_PASSWORD__';
GRANT SELECT, SHOW VIEW, TRIGGER, EVENT ON bengkel_latihan.* TO 'bengkel_backup'@'localhost';
GRANT RELOAD, REPLICATION CLIENT, SHOW_ROUTINE ON *.* TO 'bengkel_backup'@'localhost';
