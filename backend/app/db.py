"""Koneksi MySQL: akun aplikasi (bukan root) + connection pool. Panduan 8.4 no.1."""
import os
import threading
from contextlib import contextmanager

from dotenv import load_dotenv
from fastapi import HTTPException
from mysql.connector import pooling

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(ROOT, ".env"))

# Pool dibuat SEKALI saat aplikasi start; tiap request meminjam koneksi lalu mengembalikannya.
POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "10"))
pool = pooling.MySQLConnectionPool(
    pool_name="bengkel_pool",
    pool_size=POOL_SIZE,
    host=os.environ["MYSQL_HOST"],
    port=int(os.environ["MYSQL_PORT"]),
    user=os.environ["MYSQL_USER"],          # bengkel_latihan_app, BUKAN root
    password=os.environ["MYSQL_PASSWORD"],
    database=os.environ["MYSQL_DATABASE"],
)

# Pool mysql-connector TIDAK mengantre: saat semua koneksi terpakai ia langsung error (500).
# Semaphore = penghitung izin. Permintaan ke-11 menunggu giliran, maksimal 30 detik.
TUNGGU_DETIK = 30
_izin = threading.BoundedSemaphore(POOL_SIZE)


@contextmanager
def get_cursor(aktor: str | None = None):
    """Pinjam koneksi dari pool; .close() di akhir = dikembalikan ke pool, bukan diputus.

    aktor = username yang login di aplikasi, disimpan di @app_user untuk trigger audit.
    Pool me-reset sesi saat koneksi dikembalikan, jadi nilainya tidak terbawa ke request lain.
    """
    if not _izin.acquire(timeout=TUNGGU_DETIK):
        raise HTTPException(503, "Server sedang penuh, coba lagi")
    try:
        conn = pool.get_connection()
        cur = None
        try:
            cur = conn.cursor(dictionary=True)
            if aktor:
                cur.execute("SET @app_user = %s", (aktor,))
            yield conn, cur
        finally:
            if cur is not None:
                cur.close()
            conn.close()
    finally:
        _izin.release()
