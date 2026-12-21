-- Database KECIL khusus demo SQL Injection. Terpisah dari bengkel_latihan, isinya data palsu.
DROP DATABASE IF EXISTS bengkel_demo_sqli;
CREATE DATABASE bengkel_demo_sqli CHARACTER SET utf8mb4;
CREATE TABLE bengkel_demo_sqli.users (
    id_user  INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    sandi    CHAR(64)    NOT NULL,          -- hash SHA-256, hanya untuk demo; aplikasi asli memakai bcrypt
    role     VARCHAR(20) NOT NULL
);
INSERT INTO bengkel_demo_sqli.users (username, sandi, role) VALUES
    ('admin',    SHA2(UUID(), 256), 'admin'),
    ('operator', SHA2(UUID(), 256), 'operator'),
    ('manajer',  SHA2(UUID(), 256), 'manajer');
-- Akun demo hanya boleh membaca satu tabel ini
DROP USER IF EXISTS 'demo_sqli'@'localhost';
CREATE USER 'demo_sqli'@'localhost' IDENTIFIED BY 'demo-lokal-saja';
GRANT SELECT ON bengkel_demo_sqli.users TO 'demo_sqli'@'localhost';
