"""Uji 4e: commit normal, rollback (stok kurang), dan 10 request bersamaan berebut stok 5.
Jalankan saat backend hidup di port 8001:  .\\.venv\\Scripts\\python.exe database\\uji_checkout.py
"""
import json
import os
import subprocess
import threading
import urllib.error
import urllib.request

from dotenv import load_dotenv

load_dotenv(".env")
BASE = "http://127.0.0.1:8001"
MYSQL = r"C:\laragon\bin\mysql\mysql-8.4.3-winx64\bin\mysql.exe"


def sql(q):  # dibaca sebagai root, hanya untuk menyiapkan & memeriksa bukti
    return subprocess.run([MYSQL, "-u", "root", "-h", "127.0.0.1", "-N", "bengkel_latihan", "-e", q],
                          capture_output=True, text=True, check=True).stdout.strip()


def post(path, body, token=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json",
                                          **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


tok = post("/api/login", {"username": "operator", "sandi": os.environ["SEED_OPERATOR_PASSWORD"]})[1]["token"]
mek = int(sql("SELECT id_mekanik FROM mekanik WHERE status_mekanik='Aktif' ORDER BY id_mekanik LIMIT 1"))
dasar = {"id_pelanggan": 1, "id_mekanik": mek, "id_layanan": 1, "plat_nomor": "D 1234 LAT"}


def hitung():
    return sql("SELECT (SELECT COUNT(*) FROM transaksi_servis),(SELECT COUNT(*) FROM detail_sparepart),"
               "(SELECT GROUP_CONCAT(CONCAT(id_sparepart,':',stok)) FROM sparepart WHERE id_sparepart IN (1,2,3))")


print("== A. COMMIT normal (2 item)")
print("   sebelum :", hitung())
print("  ", post("/api/checkout", {**dasar, "items": [{"id_sparepart": 1, "qty": 2}, {"id_sparepart": 2, "qty": 1}]}, tok))
print("   sesudah :", hitung())

print("== B. ROLLBACK: item #1 cukup (sudah ditulis), item #2 stoknya diset 3 lalu diminta 5")
sql("UPDATE sparepart SET stok=3 WHERE id_sparepart=2")
sebelum = hitung()
print("   sebelum :", sebelum)
print("  ", post("/api/checkout", {**dasar, "items": [{"id_sparepart": 1, "qty": 1}, {"id_sparepart": 2, "qty": 5}]}, tok))
sesudah = hitung()
print("   sesudah :", sesudah, "-> TIDAK BERUBAH" if sebelum == sesudah else "-> BERUBAH (SALAH!)")

print("== C. 10 request BERSAMAAN, masing-masing beli 1 sparepart #3 yang stoknya diset 5")
sql("UPDATE sparepart SET stok=5 WHERE id_sparepart=3")
trx_awal = int(sql("SELECT COUNT(*) FROM detail_sparepart WHERE id_sparepart=3"))
hasil = []
mulai = threading.Barrier(10)


def kerja():
    mulai.wait()   # semua thread dilepas di detik yang sama
    hasil.append(post("/api/checkout", {**dasar, "items": [{"id_sparepart": 3, "qty": 1}]}, tok)[0])


th = [threading.Thread(target=kerja) for _ in range(10)]
[t.start() for t in th]
[t.join() for t in th]
print("   kode respons:", sorted(hasil))
print("   201 =", hasil.count(201), "| 409 =", hasil.count(409))
print("   stok #3 akhir =", sql("SELECT stok FROM sparepart WHERE id_sparepart=3"),
      "| detail baru #3 =", int(sql("SELECT COUNT(*) FROM detail_sparepart WHERE id_sparepart=3")) - trx_awal)
print("   stok negatif di seluruh tabel =", sql("SELECT COUNT(*) FROM sparepart WHERE stok < 0"))

print("== D. operator tanpa token / data salah")
print("   tanpa token  :", post("/api/checkout", {**dasar, "items": [{"id_sparepart": 1, "qty": 1}]})[0])
print("   qty = 0      :", post("/api/checkout", {**dasar, "items": [{"id_sparepart": 1, "qty": 0}]}, tok)[0])
print("   sparepart 999999:", post("/api/checkout", {**dasar, "items": [{"id_sparepart": 999999, "qty": 1}]}, tok))
