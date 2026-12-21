"""Langkah 4b: pelindung endpoint - wajib token Bearer yang sah + cek role."""
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .security import JWT_ALGORITHM, JWT_SECRET_KEY

_bearer = HTTPBearer(auto_error=False)


def user_saat_ini(cred: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> dict:
    """401 bila token tidak ada / tanda tangan palsu / isi diubah / kedaluwarsa."""
    if cred is None:
        raise HTTPException(401, "Token tidak ada", headers={"WWW-Authenticate": "Bearer"})
    try:
        # decode() MEMVERIFIKASI tanda tangan HMAC-SHA256 dan klaim 'exp'.
        # algorithms=[...] dikunci supaya token 'alg: none' ditolak.
        return jwt.decode(cred.credentials, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token kedaluwarsa", headers={"WWW-Authenticate": "Bearer"})
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Token tidak sah", headers={"WWW-Authenticate": "Bearer"})


def butuh_role(*role_diizinkan: str):
    """403 bila token sah tetapi role-nya tidak berhak."""
    def _cek(user: dict = Depends(user_saat_ini)) -> dict:
        if user["role"] not in role_diizinkan:
            raise HTTPException(403, f"Role '{user['role']}' tidak berhak mengakses ini")
        return user
    return _cek
