"""
LATIHAN - Langkah 4a Tahap 4: siapkan data uji JMeter (panduan 8.5 A no.1 dan 2, Tahap 4 no.5).

Hasil di jmeter/data/ (tidak di-commit, karena *.csv ada di .gitignore):
  users.csv          username,sandi   4.000 akun operator (grup Baca dan Tulis)
  users_laporan.csv  username,sandi   1.000 akun manajer  (grup Laporan, operator ditolak 403)
  ids.csv            kata_kunci       5.000 awalan plat acak dari transaksi_servis, mis. 'W 94'
  checkout.csv       id_pelanggan,id_mekanik,id_layanan,plat,id_sparepart   5.000 baris

Akun uji bernama uji_0001 dst., password-nya dari .env (UJI_PASSWORD).
Jalankan dari root folder:  .\\.venv\\Scripts\\python.exe jmeter\\siapkan_data.py
"""
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import bcrypt
import mysql.connector
from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT, ".env"))
TUJUAN = os.path.join(ROOT, "jmeter", "data")
N_OPERATOR, N_MANAJER, N_BARIS = 4000, 1000, 5000
STOK_MIN = 200   # panduan 8.5 A no.2: pastikan stok uji cukup


def hash_satu(sandi: str) -> str:
    # Cost 12, sama dengan akun asli, supaya beban login di uji sama dengan kenyataan
    return bcrypt.hashpw(sandi.encode(), bcrypt.gensalt(rounds=12)).decode("ascii")


def tulis(nama, baris):
    with open(os.path.join(TUJUAN, nama), "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows(baris)
    print(f"[OK] {nama:<18} {len(baris):>5} baris")


def main():
    sandi = os.environ.get("UJI_PASSWORD")
    if not sandi:
        sys.exit("UJI_PASSWORD belum ada di .env")
    os.makedirs(TUJUAN, exist_ok=True)
    conn = mysql.connector.connect(
        host=os.environ["MYSQL_HOST"], port=int(os.environ["MYSQL_PORT"]),
        user=os.environ["MYSQL_USER"], password=os.environ["MYSQL_PASSWORD"],
        database=os.environ["MYSQL_DATABASE"],
    )
    cur = conn.cursor()

    akun = [(f"uji_{i:04d}", "operator" if i <= N_OPERATOR else "manajer")
            for i in range(1, N_OPERATOR + N_MANAJER + 1)]
    cur.execute("SELECT username FROM users WHERE username LIKE 'uji\\_%'")
    ada = {u for (u,) in cur.fetchall()}
    baru = [a for a in akun if a[0] not in ada]
    if baru:
        with ProcessPoolExecutor() as ex:
            hashes = list(ex.map(hash_satu, [sandi] * len(baru), chunksize=20))
        cur.executemany("INSERT INTO users (username, password_hash, role) VALUES (%s,%s,%s)",
                        [(u, h, r) for (u, r), h in zip(baru, hashes)])
        conn.commit()
    print(f"[OK] akun uji: {len(baru)} dibuat, {len(ada)} sudah ada")

    tulis("users.csv", [(u, sandi) for u, r in akun if r == "operator"])
    tulis("users_laporan.csv", [(u, sandi) for u, r in akun if r == "manajer"])

    cur.execute(f"SELECT plat_nomor FROM transaksi_servis ORDER BY RAND() LIMIT {N_BARIS}")
    plat = [p for (p,) in cur.fetchall()]
    # Kata kunci = awalan plat seperti yang diketik pengguna: 'W 9421 SL' -> 'W 94'
    tulis("ids.csv", [(f"{p.split()[0]} {p.split()[1][:2]}",) for p in plat])

    def acak(sql):
        cur.execute(sql)
        ids = [i for (i,) in cur.fetchall()]
        return [ids[k % len(ids)] for k in range(N_BARIS)]

    tulis("checkout.csv", list(zip(
        acak("SELECT id_pelanggan FROM pelanggan ORDER BY RAND()"),
        acak("SELECT id_mekanik FROM mekanik WHERE status_mekanik='Aktif' ORDER BY RAND()"),
        acak("SELECT id_layanan FROM layanan ORDER BY RAND()"),
        plat,
        acak(f"SELECT id_sparepart FROM sparepart WHERE stok >= {STOK_MIN} ORDER BY RAND()"),
    )))
    conn.close()


if __name__ == "__main__":
    main()
