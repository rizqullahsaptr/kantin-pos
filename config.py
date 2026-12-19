"""Konfigurasi aplikasi — dipisahkan dari logika bisnis (Modul 7 poin I).

Semua nilai dapat ditimpa lewat environment variable, sehingga kredensial
tidak perlu ditulis di dalam kode.
"""
import os
from secrets import token_hex
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Lokasi database kerja (salinan/rekonstruksi dari Modul 5).
DATABASE_PATH = Path(os.environ.get("KANTIN_DB", BASE_DIR / "database" / "kantin_pos.db"))

# SECRET_KEY hanya untuk menandatangani cookie session. Nilai contoh dipakai
# agar aplikasi bisa dijalankan lokal; untuk penggunaan nyata ganti lewat
# environment variable.
SECRET_KEY = os.environ.get("KANTIN_SECRET_KEY", token_hex(32))

# Batas ukuran angka agar validasi range punya acuan yang jelas.
HARGA_MAKS = 100_000_000        # Rp100 juta per produk
STOK_MAKS = 1_000_000           # jumlah stok maksimum yang wajar
JUMLAH_MAKS_PER_ITEM = 10_000   # batas jumlah per baris transaksi
