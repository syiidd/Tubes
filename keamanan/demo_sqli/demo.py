"""DEMO SQL Injection (Tahap 6 no.8). SENGAJA RENTAN, jangan dipakai di aplikasi utama.

Pengaman: program terpisah dari backend/, hanya mendengar di 127.0.0.1, memakai database
bengkel_demo_sqli berisi data palsu, akun MySQL-nya hanya punya SELECT pada satu tabel,
dan tidak mau menyala tanpa DEMO_SQLI=1.

    $env:DEMO_SQLI = "1"; .\\.venv\\Scripts\\python.exe keamanan\\demo_sqli\\demo.py
"""
import hashlib
import html
import os
import sys
from urllib.parse import parse_qs

import mysql.connector
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

if os.getenv("DEMO_SQLI") != "1":
    sys.exit("Demo rentan terkunci. Isi DEMO_SQLI=1 untuk menjalankannya di laptop sendiri.")

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def jalankan(sql: str, param: tuple = ()):
    conn = mysql.connector.connect(host="localhost", port=3306, user="demo_sqli",
                                   password="demo-lokal-saja", database="bengkel_demo_sqli")
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, param)
        return cur.fetchall()
    finally:
        conn.close()


def login_rentan(username: str, sandi: str):
    # RENTAN: input disambung langsung ke teks SQL, jadi input bisa mengubah perintahnya
    sql = ("SELECT id_user, username, role FROM users "
           "WHERE username = '" + username + "' AND sandi = '" + hashlib.sha256(sandi.encode()).hexdigest() + "'")
    return sql, "(tidak ada, semua sudah menyatu di teks SQL)", jalankan(sql)


def login_aman(username: str, sandi: str):
    # AMAN: teks SQL tetap, input dikirim terpisah sebagai parameter dan selalu dianggap data
    sql = "SELECT id_user, username, role FROM users WHERE username = %s AND sandi = %s"
    param = (username, hashlib.sha256(sandi.encode()).hexdigest())
    return sql, repr(param), jalankan(sql, param)


GAYA = """body{font:16px/1.5 "Segoe UI",sans-serif;max-width:900px;margin:24px auto;padding:0 24px;color:#000}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:20px 0 6px}label{display:block;margin:10px 0}
input{font:15px Consolas,monospace;width:100%;padding:8px;border:1px solid #555;box-sizing:border-box}
button{font:inherit;padding:8px 20px;background:#000;color:#fff;border:0}pre{background:#f2f2f2;padding:12px;white-space:pre-wrap;overflow-wrap:anywhere;margin:0}
.hasil{font-size:19px;font-weight:700;padding:10px 14px;border:2px solid;margin-top:18px}.bobol{color:#a40000}.tolak{color:#006400}"""


def halaman(jalur: str, username="", isi=""):
    judul = {"rentan": "Versi RENTAN: input disambung ke SQL", "aman": "Versi AMAN: prepared statement"}[jalur]
    return HTMLResponse(f"""<!doctype html><html lang=id><meta charset=utf-8><title>Demo SQLi {jalur}</title><style>{GAYA}</style>
<h1>{judul}</h1><p style="margin:0">Demo lokal, database bengkel_demo_sqli (data palsu)</p>
<form method=post><label>Username<input name=username value="{html.escape(username)}"></label>
<label>Sandi<input name=sandi value="asal"></label><button>Login</button></form>{isi}""")


@app.get("/{jalur}/login")
def form(jalur: str):
    return halaman(jalur) if jalur in ("rentan", "aman") else HTMLResponse("Tidak ada", 404)


def proses(jalur, fungsi, username, sandi):
    try:
        sql, param, baris = fungsi(username, sandi)
    except mysql.connector.Error as e:
        return halaman(jalur, username, f"<div class='hasil tolak'>Error MySQL: {html.escape(str(e))}</div>")
    if baris:
        hasil = f"<div class='hasil bobol'>LOGIN BERHASIL sebagai {html.escape(baris[0]['username'])} (role {html.escape(baris[0]['role'])}), {len(baris)} baris cocok</div>"
    else:
        hasil = "<div class='hasil tolak'>LOGIN DITOLAK: username atau sandi salah (0 baris cocok)</div>"
    return halaman(jalur, username, f"<h2>SQL yang diterima MySQL</h2><pre>{html.escape(sql)}</pre>"
                                    f"<h2>Parameter terpisah</h2><pre>{html.escape(param)}</pre>{hasil}")


async def isian(req: Request):
    f = parse_qs((await req.body()).decode(), keep_blank_values=True)
    return f.get("username", [""])[0], f.get("sandi", [""])[0]


@app.post("/rentan/login")
async def post_rentan(req: Request):
    return proses("rentan", login_rentan, *await isian(req))


@app.post("/aman/login")
async def post_aman(req: Request):
    return proses("aman", login_aman, *await isian(req))


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8099)
