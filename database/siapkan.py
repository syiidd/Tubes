"""Dipakai docker-compose: mengisi database SEKALI saja, yaitu ketika masih kosong.

Aman dijalankan setiap `docker compose up`: kalau data sudah ada, tidak ada yang diubah.
Berjalan sebagai root karena TRUNCATE dan LOAD DATA adalah pekerjaan admin, bukan aplikasi.
"""
import os
import sys

import mysql.connector

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "generator")]
import generate_data
import seed_users


def jumlah(tabel: str) -> int:
    conn = mysql.connector.connect(host=os.environ["MYSQL_HOST"], port=int(os.environ["MYSQL_PORT"]),
                                   user=os.environ["MYSQL_USER"], password=os.environ["MYSQL_PASSWORD"],
                                   database=os.environ["MYSQL_DATABASE"])
    try:
        cur = conn.cursor()
        cur.execute(f"SELECT COUNT(*) FROM {tabel}")   # nama tabel ditulis di kode, bukan dari user
        return cur.fetchone()[0]
    finally:
        conn.close()


if jumlah("transaksi_servis") == 0:
    print("Database kosong, mengisi 1 juta baris (beberapa menit)...", flush=True)
    generate_data.generate_csv_files()
    print(f"Data dimuat dalam {generate_data.load_to_mysql():.0f} detik.", flush=True)
else:
    print("Data transaksi sudah ada, dilewati.")

if jumlah("users") == 0:
    seed_users.main()
else:
    print("Akun login sudah ada, dilewati.")
