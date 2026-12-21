"""bcrypt untuk cek password, JWT untuk token login. Kunci dari .env (Tahap 6 no.7)."""
import datetime as dt
import os

import bcrypt
import jwt
from dotenv import load_dotenv

# Muat .env di sini juga, supaya tidak bergantung pada urutan import modul lain
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".env"))

JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
JWT_ALGORITHM = "HS256"


def cek_password(plain: str, password_hash: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), password_hash.encode("utf-8"))


def buat_token(id_user: int, username: str, role: str) -> str:
    sekarang = dt.datetime.now(dt.timezone.utc)
    payload = {
        "sub": str(id_user),
        "username": username,
        "role": role,
        "iat": sekarang,
        "exp": sekarang + dt.timedelta(minutes=JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
