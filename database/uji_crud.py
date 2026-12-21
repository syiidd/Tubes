"""Uji 4f: CRUD pelanggan & sparepart (backend hidup di port 8001)."""
import json
import os
import subprocess
import urllib.error
import urllib.request

from dotenv import load_dotenv

load_dotenv(".env")
BASE = "http://127.0.0.1:8001"
MYSQL = r"C:\laragon\bin\mysql\mysql-8.4.3-winx64\bin\mysql.exe"


def call(method, path, token=None, body=None):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json",
                                          **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        return e.code, (json.loads(raw) if raw else None)


def login(u):
    return call("POST", "/api/login", body={"username": u, "sandi": os.environ[f"SEED_{u.upper()}_PASSWORD"]})[1]["token"]


adm, opr, mgr = login("admin"), login("operator"), login("manajer")
pel = {"nama_pelanggan": "Uji Latihan", "kota": "Bandung", "alamat": "Jl. Telekomunikasi 1",
       "nomor_telepon": "081234567890", "nik": "3273010101010001", "email": "uji.latihan@contoh.test"}

print("== PELANGGAN")
s, r = call("POST", "/api/pelanggan", opr, pel); pid = r["id_pelanggan"] if s == 201 else None
print(" C  create (operator)        :", s, r)
print(" R  read (manajer)           :", *call("GET", f"/api/pelanggan/{pid}", mgr))
print(" R  list q=Uji&kota=Bandung  :", (lambda x: (x[0], [d["nama_pelanggan"] for d in x[1]["data"]]))(call("GET", "/api/pelanggan?q=Uji&kota=Bandung", mgr)))
print(" U  update alamat (operator) :", *call("PUT", f"/api/pelanggan/{pid}", opr, {**pel, "alamat": "Jl. Baru 99"}))
print("    NIK di DB (dekripsi root):", subprocess.run([MYSQL, "-u", "root", "-h", "127.0.0.1", "-N", "bengkel_latihan", "-e",
      f"SELECT CAST(AES_DECRYPT(nik_encrypted,'{os.environ['AES_ENCRYPTION_KEY']}') AS CHAR), HEX(LEFT(nik_encrypted,8)) FROM pelanggan WHERE id_pelanggan={pid}"],
      capture_output=True, text=True).stdout.strip())
print(" x  create email duplikat    :", *call("POST", "/api/pelanggan", opr, pel))
print(" x  create NIK 15 digit      :", call("POST", "/api/pelanggan", opr, {**pel, "nik": "123"})[0])
print(" x  manajer create           :", *call("POST", "/api/pelanggan", mgr, pel))
print(" x  operator delete          :", *call("DELETE", f"/api/pelanggan/{pid}", opr))
print(" x  admin delete pelanggan #1 (punya transaksi):", *call("DELETE", "/api/pelanggan/1", adm))
print(" D  admin delete pelanggan baru:", *call("DELETE", f"/api/pelanggan/{pid}", adm))
print(" R  read setelah dihapus     :", *call("GET", f"/api/pelanggan/{pid}", mgr))

print("== SPAREPART")
sp = {"kode_part": "UJI-LAT-001", "nama_sparepart": "Kampas Rem Uji", "merek": "Latihan", "harga_satuan": 150000, "stok": 10}
s, r = call("POST", "/api/sparepart", opr, sp); sid = r["id_sparepart"] if s == 201 else None
print(" C  create (operator)        :", s, r)
print(" U  update stok=25           :", *call("PUT", f"/api/sparepart/{sid}", opr, {**sp, "stok": 25, "stok_awal": 10}))
print(" x  update stok basi (form dibuka saat stok 10):", *call("PUT", f"/api/sparepart/{sid}", opr, {**sp, "stok": 11, "stok_awal": 10}))
print(" x  update stok=-1           :", call("PUT", f"/api/sparepart/{sid}", opr, {**sp, "stok": -1, "stok_awal": 25})[0])
print(" x  admin delete sparepart #1 (dipakai detail):", *call("DELETE", "/api/sparepart/1", adm))
print(" D  admin delete sparepart baru:", *call("DELETE", f"/api/sparepart/{sid}", adm))

print("== DB: akun aplikasi tetap TIDAK bisa DELETE tabel lain")
env = {**os.environ, "MYSQL_PWD": os.environ["MYSQL_PASSWORD"]}
for q in ("DELETE FROM transaksi_servis WHERE id_transaksi=-1", "DELETE FROM users WHERE id_user=-1"):
    p = subprocess.run([MYSQL, "-u", os.environ["MYSQL_USER"], "-h", "127.0.0.1", "bengkel_latihan", "-e", q],
                       capture_output=True, text=True, env=env)
    print(" ", q.split(" WHERE")[0], "->", (p.stderr.strip() or "BERHASIL (SALAH!)"))
