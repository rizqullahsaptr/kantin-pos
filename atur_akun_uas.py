from getpass import getpass
from hashlib import pbkdf2_hmac
from pathlib import Path
from secrets import token_bytes
import sqlite3


def main():
    database = Path(__file__).resolve().parent / "database" / "kantin_pos.db"
    with sqlite3.connect(database.as_uri() + "?mode=rw", uri=True) as connection:
        accounts = connection.execute("SELECT id_pengguna, username, role FROM pengguna ORDER BY role, username").fetchall()
        for index, (_, username, role) in enumerate(accounts, 1):
            print(f"{index}. {username} ({role})")
        selection = input("Nomor akun yang ingin diatur ulang: ").strip()
        if not selection.isdecimal() or not 1 <= int(selection) <= len(accounts):
            raise SystemExit("Nomor akun tidak dikenal.")
        password = getpass("Kata sandi baru: ")
        if len(password) < 8 or password != getpass("Ulangi kata sandi: "):
            raise SystemExit("Gunakan minimal delapan karakter dan ulangi dengan sama persis.")
        salt = token_bytes(16)
        iterations = 240_000
        hashed = pbkdf2_hmac("sha256", password.encode(), salt, iterations)
        encoded = "$".join(("pbkdf2_sha256", str(iterations), salt.hex(), hashed.hex()))
        connection.execute("UPDATE pengguna SET password=? WHERE id_pengguna=?", (encoded, accounts[int(selection)-1][0]))
    print("Kata sandi akun lokal tersimpan.")


if __name__ == "__main__":
    main()
