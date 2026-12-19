"""Initialize a local SQLite database using synthetic products."""
from contextlib import closing
from getpass import getpass
from hashlib import pbkdf2_hmac
from pathlib import Path
from secrets import token_bytes
import sqlite3

from config import DATABASE_PATH

if DATABASE_PATH.exists():
    raise SystemExit("Database sudah ada. Pilih file baru lewat KANTIN_DB.")

users = []
for role, name in (("kasir", "Kasir Demo"), ("pemilik", "Pemilik Demo")):
    password = getpass(f"Buat kata sandi untuk akun {role}: ")
    if len(password) < 8:
        raise SystemExit("Kata sandi minimal 8 karakter.")
    salt = token_bytes(16)
    rounds = 260_000
    digest = pbkdf2_hmac("sha256", password.encode(), salt, rounds)
    encoded = "$".join(("pbkdf2_sha256", str(rounds), salt.hex(), digest.hex()))
    users.append((name, role, encoded, role))

schema = Path(__file__).with_name("database") / "schema.sql"
with DATABASE_PATH.open("xb"):
    pass
with closing(sqlite3.connect(DATABASE_PATH)) as connection, connection:
    connection.executescript(schema.read_text(encoding="utf-8-sig"))
    connection.executemany(
        "INSERT INTO pengguna (nama, username, password, role) VALUES (?, ?, ?, ?)", users
    )
    connection.executemany(
        "INSERT INTO produk (nama_produk, kategori, harga, stok, stok_minimum) VALUES (?, ?, ?, ?, ?)",
        [
            ("Nasi Ayam", "Makanan", 15000, 20, 5),
            ("Nasi Goreng", "Makanan", 13000, 4, 5),
            ("Mie Goreng", "Makanan", 12000, 20, 5),
            ("Es Teh", "Minuman", 5000, 25, 5),
            ("Es Jeruk", "Minuman", 7000, 22, 5),
        ],
    )
print(f"Database demo siap: {DATABASE_PATH}")
