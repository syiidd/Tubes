"""
LATIHAN - Langkah 3: isi tabel users (login multi-role) dengan password ter-hash bcrypt.

Panduan:
  - Tahap 3 no.1  : login pengguna dengan role berbeda
  - Tahap 6 no.7  : kata sandi pengguna aplikasi di-hash (bcrypt/argon2), kunci tidak di kode
Password TIDAK ditulis di file ini; dibaca dari .env (SEED_*_PASSWORD).
Koneksi memakai akun aplikasi (bukan root), cukup hak INSERT/UPDATE.

Jalankan dari root folder:  .\\.venv\\Scripts\\python.exe database\\seed_users.py
"""
import os

import bcrypt
import mysql.connector
from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT, ".env"))

# (username, role, nama variabel .env yang menyimpan password-nya)
AKUN = [
    ("admin", "admin", "SEED_ADMIN_PASSWORD"),
    ("operator", "operator", "SEED_OPERATOR_PASSWORD"),
    ("manajer", "manajer", "SEED_MANAJER_PASSWORD"),
]


def main():
    conn = mysql.connector.connect(
        host=os.environ["MYSQL_HOST"],
        port=int(os.environ["MYSQL_PORT"]),
        user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
        database=os.environ["MYSQL_DATABASE"],
    )
    cur = conn.cursor()
    for username, role, env_key in AKUN:
        plain = os.environ[env_key]
        # gensalt(rounds=12): tiap hash punya salt acak sendiri, cost 2^12 putaran
        hashed = bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("ascii")
        # Parameterized query (%s): nilai dikirim terpisah dari perintah SQL -> aman dari SQL Injection.
        # ON DUPLICATE KEY UPDATE: aman dijalankan ulang tanpa butuh hak DELETE.
        cur.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s) "
            "ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash), role = VALUES(role)",
            (username, hashed, role),
        )
        print(f"[OK] {username:<9} role={role:<9} hash={hashed[:20]}...")
    conn.commit()
    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
