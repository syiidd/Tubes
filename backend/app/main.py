"""
Backend Bengkel (LATIHAN) - Langkah 4a: kerangka + POST /api/login
Jalankan dari root folder:
    .\\.venv\\Scripts\\python.exe -m uvicorn backend.app.main:app --port 8000
"""
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

from .auth import butuh_role, user_saat_ini
from .db import get_cursor
from .security import buat_token, cek_password

app = FastAPI(title="Bengkel SBD - Latihan")


class LoginRequest(BaseModel):
    username: str
    sandi: str   # nama field mengikuti contoh body JMeter di panduan 8.5 B.4


@app.get("/api/health")
def health():
    with get_cursor() as (_, cur):
        cur.execute("SELECT CURRENT_USER() AS akun_db")
        return {"status": "ok", **cur.fetchone()}


@app.post("/api/login")
def login(body: LoginRequest):
    with get_cursor() as (_, cur):
        # Parameterized query: aman dari SQL Injection
        cur.execute(
            "SELECT id_user, username, password_hash, role, is_active "
            "FROM users WHERE username = %s",
            (body.username,),
        )
        user = cur.fetchone()
    # Pesan error SAMA untuk "user tidak ada" dan "password salah",
    # supaya penyerang tidak bisa menebak username mana yang terdaftar.
    if not user or not user["is_active"] or not cek_password(body.sandi, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Username atau sandi salah")
    token = buat_token(user["id_user"], user["username"], user["role"])
    return {"token": token, "role": user["role"]}


# ---------------- Langkah 4b: endpoint terlindungi ----------------
@app.get("/api/me")
def profil_saya(user: dict = Depends(user_saat_ini)):
    """Semua role yang login boleh."""
    return {"id_user": int(user["sub"]), "username": user["username"], "role": user["role"]}


@app.get("/api/admin/users")
def daftar_users(_: dict = Depends(butuh_role("admin"))):
    """Hanya admin. password_hash sengaja TIDAK ikut dikirim."""
    with get_cursor() as (_c, cur):
        cur.execute("SELECT id_user, username, role, is_active FROM users ORDER BY id_user")
        return cur.fetchall()


# ---------------- Langkah 4c: pencarian + filter + paginasi tabel besar ----------------
import datetime as _dt
from typing import Literal

from fastapi import Query

UKURAN_HALAMAN = 20  # panduan 8.4 no.2: LIMIT 20


def awalan(q: str) -> str:
    """Pola LIKE 'awalan%' dengan karakter khusus LIKE dari user di-escape."""
    return q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


@app.get("/api/transaksi")
def cari_transaksi(
    q: str | None = Query(None, min_length=1, max_length=15, description="Awalan plat nomor, mis. 'AB 10'"),
    status: Literal["Lunas", "Pending", "Batal"] | None = None,
    dari: _dt.date | None = None,
    sampai: _dt.date | None = None,
    page: int = Query(1, ge=1, le=1000),
    _: dict = Depends(user_saat_ini),
):
    kondisi, param = [], []
    if q:
        # LIKE 'awalan%' (BUKAN '%kata%') supaya indeks idx_trx_plat_nomor terpakai.
        kondisi.append("plat_nomor LIKE %s")
        param.append(awalan(q))
    if status:
        kondisi.append("status_pembayaran = %s")
        param.append(status)
    if dari:
        kondisi.append("tanggal_transaksi >= %s")
        param.append(dari)
    if sampai:
        kondisi.append("tanggal_transaksi < %s")          # < hari berikutnya = sampai akhir hari itu
        param.append(sampai + _dt.timedelta(days=1))
    where = ("WHERE " + " AND ".join(kondisi)) if kondisi else ""

    offset = (page - 1) * UKURAN_HALAMAN
    # Ambil 21 baris DULU (subquery t), baru JOIN nama pelanggan & layanan.
    # Jadi yang di-JOIN hanya 21 baris, bukan seluruh hasil pencarian.
    sql = (
        "SELECT t.*, p.nama_pelanggan, l.nama_layanan FROM ("
        "  SELECT id_transaksi, id_pelanggan, id_mekanik, id_layanan, plat_nomor, "
        "         tanggal_transaksi, total_bayar, status_pembayaran "
        f" FROM transaksi_servis {where} "
        "  ORDER BY tanggal_transaksi DESC, id_transaksi DESC LIMIT %s OFFSET %s"
        ") AS t "
        "JOIN pelanggan p ON p.id_pelanggan = t.id_pelanggan "
        "JOIN layanan l ON l.id_layanan = t.id_layanan "
        "ORDER BY t.tanggal_transaksi DESC, t.id_transaksi DESC"
    )
    with get_cursor() as (_c, cur):
        # Ambil 21 baris: baris ke-21 hanya penanda "masih ada halaman berikutnya",
        # jadi tidak perlu COUNT(*) yang mahal di 1 juta baris.
        cur.execute(sql, (*param, UKURAN_HALAMAN + 1, offset))
        rows = cur.fetchall()
    ada_berikutnya = len(rows) > UKURAN_HALAMAN
    return {"page": page, "ukuran": UKURAN_HALAMAN, "ada_berikutnya": ada_berikutnya,
            "data": rows[:UKURAN_HALAMAN]}


# ---------------- Langkah 4d: laporan bulanan (agregasi) ----------------
@app.get("/api/laporan/bulanan")
def laporan_bulanan(
    tahun: int = Query(..., ge=2000, le=2100),
    _: dict = Depends(butuh_role("admin", "manajer")),   # operator tidak boleh lihat laporan keuangan
):
    awal, akhir = _dt.date(tahun, 1, 1), _dt.date(tahun + 1, 1, 1)
    with get_cursor() as (_c, cur):
        # 1) Total per bulan: GROUP BY mengelompokkan ~600 ribu baris menjadi 12 baris.
        cur.execute(
            "SELECT EXTRACT(YEAR_MONTH FROM tanggal_transaksi) AS bulan, "
            "       COUNT(*) AS jumlah_transaksi, SUM(total_bayar) AS total_pendapatan "
            "FROM transaksi_servis "
            "WHERE status_pembayaran = 'Lunas' "
            "  AND tanggal_transaksi >= %s AND tanggal_transaksi < %s "
            "GROUP BY bulan ORDER BY bulan",
            (awal, akhir),
        )
        per_bulan = cur.fetchall()
        # 2) Top 10 layanan: agregasi DULU di tabel besar, baru JOIN 10 baris hasilnya ke layanan.
        cur.execute(
            "SELECT l.id_layanan, l.nama_layanan, x.jumlah_transaksi, x.total_pendapatan "
            "FROM (SELECT id_layanan, COUNT(*) AS jumlah_transaksi, SUM(total_bayar) AS total_pendapatan "
            "      FROM transaksi_servis "
            "      WHERE status_pembayaran = 'Lunas' "
            "        AND tanggal_transaksi >= %s AND tanggal_transaksi < %s "
            "      GROUP BY id_layanan ORDER BY total_pendapatan DESC LIMIT 10) AS x "
            "JOIN layanan l ON l.id_layanan = x.id_layanan "
            "ORDER BY x.total_pendapatan DESC",
            (awal, akhir),
        )
        top10 = cur.fetchall()
    for r in per_bulan:
        r["bulan"] = f"{str(r['bulan'])[:4]}-{str(r['bulan'])[4:]}"
    return {"tahun": tahun, "per_bulan": per_bulan, "top10_layanan": top10}


# ---------------- Langkah 4e: checkout = transaksi ACID multi-tabel ----------------
import re as _re
from typing import Annotated

from pydantic import AfterValidator, Field


class ItemSparepart(BaseModel):
    id_sparepart: int = Field(gt=0)
    qty: int = Field(gt=0, le=100)


# Plat Indonesia: 1-2 huruf wilayah, 1-4 angka (tidak diawali 0), 1-3 huruf seri. Contoh: D 1234 ABC
POLA_PLAT = _re.compile(r"([A-Z]{1,2})\s*([1-9][0-9]{0,3})\s*([A-Z]{1,3})")


def rapikan_plat(nilai: str) -> str:
    """'d1234abc' -> 'D 1234 ABC'. Format seragam supaya pencarian awalan plat selalu cocok."""
    cocok = POLA_PLAT.fullmatch(nilai.strip().upper())
    if not cocok:
        raise ValueError("Format plat nomor salah. Contoh yang benar: D 1234 ABC")
    return " ".join(cocok.groups())


class CheckoutRequest(BaseModel):
    id_pelanggan: int = Field(gt=0)
    id_mekanik: int = Field(gt=0)
    id_layanan: int = Field(gt=0)
    plat_nomor: Annotated[str, Field(max_length=15), AfterValidator(rapikan_plat)]
    items: list[ItemSparepart] = Field(min_length=1, max_length=20)


@app.post("/api/checkout", status_code=201)   # panduan 8.5: assertion 201 untuk checkout
def checkout(body: CheckoutRequest, _: dict = Depends(butuh_role("admin", "operator"))):
    # Gabungkan item ganda & urutkan id -> semua request mengunci baris dengan URUTAN SAMA (cegah deadlock)
    qty_per_part: dict[int, int] = {}
    for it in body.items:
        qty_per_part[it.id_sparepart] = qty_per_part.get(it.id_sparepart, 0) + it.qty
    ids = sorted(qty_per_part)

    with get_cursor(_["username"]) as (conn, cur):
        try:
            conn.start_transaction()                                  # START TRANSACTION

            cur.execute("SELECT id_pelanggan FROM pelanggan WHERE id_pelanggan=%s", (body.id_pelanggan,))
            ok_pel = cur.fetchone()
            cur.execute("SELECT id_mekanik FROM mekanik WHERE id_mekanik=%s AND status_mekanik='Aktif'", (body.id_mekanik,))
            ok_mek = cur.fetchone()
            cur.execute("SELECT harga FROM layanan WHERE id_layanan=%s", (body.id_layanan,))
            lay = cur.fetchone()
            if not (ok_pel and ok_mek and lay):
                raise HTTPException(404, "Pelanggan / mekanik aktif / layanan tidak ditemukan")

            # SELECT ... FOR UPDATE: kunci baris stok sampai COMMIT/ROLLBACK.
            # Request lain yang mau baris yang sama harus ANTRE di sini.
            tanda = ",".join(["%s"] * len(ids))
            cur.execute(
                f"SELECT id_sparepart, harga_satuan, stok FROM sparepart "
                f"WHERE id_sparepart IN ({tanda}) ORDER BY id_sparepart FOR UPDATE",
                ids,
            )
            stok = {r["id_sparepart"]: r for r in cur.fetchall()}
            for i in ids:
                if i not in stok:
                    raise HTTPException(404, f"Sparepart {i} tidak ditemukan")
            # Cek stok sengaja dilakukan SAAT menulis (di bawah), supaya bila item ke-2 kurang,
            # tulisan yang SUDAH terjadi (header + stok item ke-1) dibuktikan ikut di-ROLLBACK.

            total = lay["harga"] + sum(stok[i]["harga_satuan"] * qty_per_part[i] for i in ids)

            # Tabel 1: header transaksi
            cur.execute(
                "INSERT INTO transaksi_servis (id_pelanggan, id_mekanik, id_layanan, plat_nomor, "
                "tanggal_transaksi, total_bayar, status_pembayaran) VALUES (%s,%s,%s,%s,NOW(),%s,'Lunas')",
                (body.id_pelanggan, body.id_mekanik, body.id_layanan, body.plat_nomor, total),
            )
            id_trx = cur.lastrowid
            for i in ids:
                # Tabel 2: kurangi stok (syarat stok >= qty diulang sebagai pengaman kedua)
                cur.execute("UPDATE sparepart SET stok = stok - %s WHERE id_sparepart=%s AND stok >= %s",
                            (qty_per_part[i], i, qty_per_part[i]))
                if cur.rowcount != 1:
                    raise HTTPException(409, f"Stok sparepart {i} kurang (sisa {stok[i]['stok']}, diminta {qty_per_part[i]})")
                # Tabel 3: detail
                cur.execute("INSERT INTO detail_sparepart (id_transaksi, id_sparepart, qty, subtotal) "
                            "VALUES (%s,%s,%s,%s)", (id_trx, i, qty_per_part[i], stok[i]["harga_satuan"] * qty_per_part[i]))

            conn.commit()                                             # COMMIT: semua jadi permanen
        except Exception:
            conn.rollback()                                           # ROLLBACK: semua dibatalkan
            raise
    return {"id_transaksi": id_trx, "total_bayar": total, "jumlah_item": len(ids)}


# ---------------- Langkah 4f: CRUD pelanggan & sparepart ----------------
import os as _os

from mysql.connector import errorcode as _errcode
from mysql.connector.errors import IntegrityError as _IntegrityError

AES_KEY = _os.environ["AES_ENCRYPTION_KEY"]   # kunci dari .env, tidak ditulis di kode (Tahap 6 no.7)
BACA = ("admin", "operator", "manajer")       # Read  : semua role
TULIS = ("admin", "operator")                 # Create/Update
HAPUS = ("admin",)                            # Delete: hanya admin


def _tangani_integrity(e: _IntegrityError, nama: str):
    if e.errno == _errcode.ER_ROW_IS_REFERENCED_2:   # 1451: masih dipakai FK (ON DELETE RESTRICT)
        raise HTTPException(409, f"{nama} tidak bisa dihapus karena masih dipakai oleh data transaksi")
    if e.errno == _errcode.ER_DUP_ENTRY:             # 1062: melanggar UNIQUE
        raise HTTPException(409, f"Data {nama} duplikat: {e.msg}")
    raise HTTPException(422, f"Data {nama} melanggar aturan tabel: {e.msg}")


# ===== PELANGGAN =====
class PelangganIn(BaseModel):
    nama_pelanggan: str = Field(min_length=2, max_length=100)
    kota: str = Field(min_length=2, max_length=50)
    alamat: str = Field(min_length=3, max_length=150)
    nomor_telepon: str = Field(pattern=r"^08\d{8,12}$")
    nik: str = Field(pattern=r"^\d{16}$")
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=120)


class PelangganUbah(PelangganIn):
    # NIK tidak pernah ditampilkan, jadi saat mengubah data lain boleh dikosongkan (NIK lama dipertahankan)
    nik: str | None = Field(default=None, pattern=r"^\d{16}$")


# NIK TIDAK pernah dikirim balik ke client (hanya disimpan terenkripsi)
_KOLOM_PEL = "id_pelanggan, nama_pelanggan, kota, alamat, nomor_telepon, email, tanggal_daftar"


@app.get("/api/pelanggan")
def list_pelanggan(q: str | None = Query(None, max_length=100), kota: str | None = None,
                   page: int = Query(1, ge=1, le=1000), _: dict = Depends(butuh_role(*BACA))):
    kondisi, param = [], []
    if q:
        kondisi.append("nama_pelanggan LIKE %s"); param.append(awalan(q))
    if kota:
        kondisi.append("kota = %s"); param.append(kota)
    where = ("WHERE " + " AND ".join(kondisi)) if kondisi else ""
    with get_cursor() as (_c, cur):
        cur.execute(f"SELECT {_KOLOM_PEL} FROM pelanggan {where} ORDER BY id_pelanggan LIMIT %s OFFSET %s",
                    (*param, UKURAN_HALAMAN + 1, (page - 1) * UKURAN_HALAMAN))
        rows = cur.fetchall()
    return {"page": page, "ada_berikutnya": len(rows) > UKURAN_HALAMAN, "data": rows[:UKURAN_HALAMAN]}


@app.get("/api/pelanggan/{id_pelanggan}")
def get_pelanggan(id_pelanggan: int, _: dict = Depends(butuh_role(*BACA))):
    with get_cursor() as (_c, cur):
        cur.execute(f"SELECT {_KOLOM_PEL} FROM pelanggan WHERE id_pelanggan=%s", (id_pelanggan,))
        row = cur.fetchone()
    if not row:
        raise HTTPException(404, "Pelanggan tidak ditemukan")
    return row


@app.post("/api/pelanggan", status_code=201)
def create_pelanggan(body: PelangganIn, _: dict = Depends(butuh_role(*TULIS))):
    with get_cursor(_["username"]) as (conn, cur):
        try:
            cur.execute(
                "INSERT INTO pelanggan (nama_pelanggan, kota, alamat, nomor_telepon, nik_encrypted, email, tanggal_daftar) "
                "VALUES (%s,%s,%s,%s, AES_ENCRYPT(%s,%s), %s, CURDATE())",
                (body.nama_pelanggan, body.kota, body.alamat, body.nomor_telepon, body.nik, AES_KEY, body.email))
            conn.commit()
        except _IntegrityError as e:
            conn.rollback(); _tangani_integrity(e, "pelanggan")
        new_id = cur.lastrowid
    return get_pelanggan(new_id, _)


@app.put("/api/pelanggan/{id_pelanggan}")
def update_pelanggan(id_pelanggan: int, body: PelangganUbah, _: dict = Depends(butuh_role(*TULIS))):
    with get_cursor(_["username"]) as (conn, cur):
        try:
            cur.execute(
                "UPDATE pelanggan SET nama_pelanggan=%s, kota=%s, alamat=%s, nomor_telepon=%s, "
                "nik_encrypted=COALESCE(AES_ENCRYPT(%s,%s), nik_encrypted), email=%s WHERE id_pelanggan=%s",
                (body.nama_pelanggan, body.kota, body.alamat, body.nomor_telepon, body.nik, AES_KEY, body.email, id_pelanggan))
            conn.commit()
        except _IntegrityError as e:
            conn.rollback(); _tangani_integrity(e, "pelanggan")
        cur.execute("SELECT 1 FROM pelanggan WHERE id_pelanggan=%s", (id_pelanggan,))
        if not cur.fetchone():
            raise HTTPException(404, "Pelanggan tidak ditemukan")
    return get_pelanggan(id_pelanggan, _)


@app.delete("/api/pelanggan/{id_pelanggan}", status_code=204)
def delete_pelanggan(id_pelanggan: int, _: dict = Depends(butuh_role(*HAPUS))):
    with get_cursor(_["username"]) as (conn, cur):
        try:
            cur.execute("DELETE FROM pelanggan WHERE id_pelanggan=%s", (id_pelanggan,))
            n = cur.rowcount
            conn.commit()
        except _IntegrityError as e:
            conn.rollback(); _tangani_integrity(e, "Pelanggan")
    if n == 0:
        raise HTTPException(404, "Pelanggan tidak ditemukan")


# ===== SPAREPART =====
class SparepartIn(BaseModel):
    kode_part: str = Field(min_length=3, max_length=30)
    nama_sparepart: str = Field(min_length=2, max_length=120)
    merek: str = Field(min_length=1, max_length=60)
    harga_satuan: float = Field(gt=0)
    stok: int = Field(ge=0)


class SparepartUbah(SparepartIn):
    stok_awal: int = Field(ge=0)   # stok yang DILIHAT user saat form dibuka (optimistic locking)


_KOLOM_SP = "id_sparepart, kode_part, nama_sparepart, merek, harga_satuan, stok"


@app.get("/api/sparepart")
def list_sparepart(q: str | None = Query(None, max_length=120), merek: str | None = None,
                   page: int = Query(1, ge=1, le=1000), _: dict = Depends(butuh_role(*BACA))):
    kondisi, param = [], []
    if q:
        kondisi.append("nama_sparepart LIKE %s"); param.append(awalan(q))
    if merek:
        kondisi.append("merek = %s"); param.append(merek)
    where = ("WHERE " + " AND ".join(kondisi)) if kondisi else ""
    with get_cursor() as (_c, cur):
        cur.execute(f"SELECT {_KOLOM_SP} FROM sparepart {where} ORDER BY id_sparepart LIMIT %s OFFSET %s",
                    (*param, UKURAN_HALAMAN + 1, (page - 1) * UKURAN_HALAMAN))
        rows = cur.fetchall()
    return {"page": page, "ada_berikutnya": len(rows) > UKURAN_HALAMAN, "data": rows[:UKURAN_HALAMAN]}


@app.get("/api/sparepart/{id_sparepart}")
def get_sparepart(id_sparepart: int, _: dict = Depends(butuh_role(*BACA))):
    with get_cursor() as (_c, cur):
        cur.execute(f"SELECT {_KOLOM_SP} FROM sparepart WHERE id_sparepart=%s", (id_sparepart,))
        row = cur.fetchone()
    if not row:
        raise HTTPException(404, "Sparepart tidak ditemukan")
    return row


@app.post("/api/sparepart", status_code=201)
def create_sparepart(body: SparepartIn, _: dict = Depends(butuh_role(*TULIS))):
    with get_cursor(_["username"]) as (conn, cur):
        try:
            cur.execute("INSERT INTO sparepart (kode_part, nama_sparepart, merek, harga_satuan, stok) VALUES (%s,%s,%s,%s,%s)",
                        (body.kode_part, body.nama_sparepart, body.merek, body.harga_satuan, body.stok))
            conn.commit()
        except _IntegrityError as e:
            conn.rollback(); _tangani_integrity(e, "sparepart")
        new_id = cur.lastrowid
    return get_sparepart(new_id, _)


@app.put("/api/sparepart/{id_sparepart}")
def update_sparepart(id_sparepart: int, body: SparepartUbah, _: dict = Depends(butuh_role(*TULIS))):
    with get_cursor(_["username"]) as (conn, cur):
        try:
            # Cegah lost update: bila stok sudah berubah sejak form dibuka (mis. karena checkout),
            # jangan timpa. FOR UPDATE menahan checkout lain sampai pengecekan + UPDATE ini selesai.
            conn.start_transaction()
            cur.execute("SELECT stok FROM sparepart WHERE id_sparepart=%s FOR UPDATE", (id_sparepart,))
            kini = cur.fetchone()
            if not kini:
                conn.rollback()
                raise HTTPException(404, "Sparepart tidak ditemukan")
            if kini["stok"] != body.stok_awal:
                conn.rollback()
                raise HTTPException(409, f"Stok sudah berubah dari {body.stok_awal} menjadi {kini['stok']} sejak form dibuka. "
                                         "Tutup form ini, lalu buka lagi untuk memakai stok terbaru")
            cur.execute("UPDATE sparepart SET kode_part=%s, nama_sparepart=%s, merek=%s, harga_satuan=%s, stok=%s "
                        "WHERE id_sparepart=%s",
                        (body.kode_part, body.nama_sparepart, body.merek, body.harga_satuan, body.stok, id_sparepart))
            conn.commit()
        except _IntegrityError as e:
            conn.rollback(); _tangani_integrity(e, "sparepart")
    return get_sparepart(id_sparepart, _)


@app.delete("/api/sparepart/{id_sparepart}", status_code=204)
def delete_sparepart(id_sparepart: int, _: dict = Depends(butuh_role(*HAPUS))):
    with get_cursor(_["username"]) as (conn, cur):
        try:
            cur.execute("DELETE FROM sparepart WHERE id_sparepart=%s", (id_sparepart,))
            n = cur.rowcount
            conn.commit()
        except _IntegrityError as e:
            conn.rollback(); _tangani_integrity(e, "Sparepart")
    if n == 0:
        raise HTTPException(404, "Sparepart tidak ditemukan")


# ---------------- Langkah 5d: pilihan untuk form checkout (hanya baca) ----------------
@app.get("/api/mekanik")
def list_mekanik(q: str = Query("", max_length=100), _: dict = Depends(butuh_role(*BACA))):
    """Hanya mekanik Aktif, karena checkout menolak yang Cuti/Nonaktif."""
    with get_cursor() as (_c, cur):
        cur.execute("SELECT id_mekanik, nama_mekanik, spesialisasi FROM mekanik "
                    "WHERE status_mekanik='Aktif' AND nama_mekanik LIKE %s ORDER BY id_mekanik LIMIT %s",
                    (awalan(q), UKURAN_HALAMAN))
        return {"data": cur.fetchall()}


@app.get("/api/layanan")
def list_layanan(q: str = Query("", max_length=100), _: dict = Depends(butuh_role(*BACA))):
    with get_cursor() as (_c, cur):
        cur.execute("SELECT id_layanan, nama_layanan, harga, durasi_menit FROM layanan "
                    "WHERE nama_layanan LIKE %s ORDER BY id_layanan LIMIT %s", (awalan(q), UKURAN_HALAMAN))
        return {"data": cur.fetchall()}


# ---------------- Langkah 5a: menyajikan frontend ----------------
# Frontend disajikan dari server yang sama (origin sama), jadi tidak perlu membuka CORS.
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from .db import ROOT as _ROOT


@app.get("/", include_in_schema=False)
def ke_frontend():
    return RedirectResponse("/app/")


app.mount("/app", StaticFiles(directory=_os.path.join(_ROOT, "frontend"), html=True), name="frontend")
