"""Service: autentikasi (Modul 7 Aktivitas 4).

Role SELALU diambil dari database, tidak pernah dari input pengguna.
"""
import hashlib
import hmac

from db import query_one


def verifikasi_password(password: str, tersimpan: str) -> bool:
    """Cocokkan password dengan hash tersimpan.

    Mendukung dua bentuk:
      - pbkdf2_sha256$iterasi$salt_hex$hash_hex  (implementasi Modul 7)
      - plaintext                                (database contoh Modul 5,
                                                  ditandai agar bisa dimigrasi)
    """
    if not tersimpan:
        return False
    if tersimpan.startswith("pbkdf2_sha256$"):
        try:
            _, iterasi, salt_hex, hash_hex = tersimpan.split("$")
            dk = hashlib.pbkdf2_hmac(
                "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterasi)
            )
            return hmac.compare_digest(dk.hex(), hash_hex)
        except (ValueError, TypeError):
            return False
    # Jalur kompatibilitas database lama (plaintext). Perbandingan tetap
    # memakai compare_digest agar tidak bocor lewat waktu respons.
    return hmac.compare_digest(password, tersimpan)


def login(username: str, password: str):
    """Kembalikan dict pengguna bila kredensial benar, selain itu None."""
    if not username or not password:
        return None
    u = query_one(
        "SELECT id_pengguna, nama, username, password, role FROM pengguna WHERE username = ?",
        (username,),
    )
    if not u:
        return None
    if not verifikasi_password(password, u["password"]):
        return None
    return {
        "id_pengguna": u["id_pengguna"],
        "nama": u["nama"],
        "username": u["username"],
        "role": u["role"],
    }
