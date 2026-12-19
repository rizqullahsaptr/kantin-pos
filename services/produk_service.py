"""Service: produk — CRUD + validasi (Modul 7 Aktivitas 5 & 6).

Delete diimplementasikan sebagai PENONAKTIFAN (FR-03), bukan hapus fisik.
Alasannya: riwayat transaksi lama harus tetap utuh dan produk sudah
direferensikan oleh detail_transaksi.
"""
from config import HARGA_MAKS, STOK_MAKS
from db import query_all, query_one, transaction


class ValidasiError(Exception):
    """Kesalahan validasi yang pesannya aman ditampilkan ke pengguna."""

    def __init__(self, pesan, field=None):
        super().__init__(pesan)
        self.pesan = pesan
        self.field = field


# ------------------------------------------------------------------ baca
def daftar_produk(hanya_aktif=False, kata_kunci=None):
    sql = ("SELECT id_produk, nama_produk, kategori, harga, stok, stok_minimum, status"
           " FROM produk")
    where, params = [], []
    if hanya_aktif:
        where.append("status = 'aktif'")
    if kata_kunci:
        where.append("(nama_produk LIKE ? OR kategori LIKE ?)")
        params += ["%%%s%%" % kata_kunci] * 2
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY nama_produk"
    return query_all(sql, tuple(params))


def ambil_produk(id_produk):
    return query_one(
        "SELECT id_produk, nama_produk, kategori, harga, stok, stok_minimum, status"
        " FROM produk WHERE id_produk = ?", (id_produk,)
    )


def produk_stok_rendah():
    """Produk aktif dengan stok DI BAWAH batas minimum (BR-05)."""
    return query_all(
        "SELECT id_produk, nama_produk, stok, stok_minimum FROM produk"
        " WHERE status = 'aktif' AND stok < stok_minimum ORDER BY nama_produk"
    )


# --------------------------------------------------------------- validasi
def _validasi(payload, id_dikecualikan=None):
    nama = (payload.get("nama_produk") or "").strip()
    kategori = (payload.get("kategori") or "").strip()
    if not nama:
        raise ValidasiError("Nama produk wajib diisi.", "nama_produk")
    if len(nama) > 50:
        raise ValidasiError("Nama produk maksimal 50 karakter.", "nama_produk")
    if len(kategori) > 30:
        raise ValidasiError("Kategori maksimal 30 karakter.", "kategori")

    def angka(kunci, label, minimum, maksimum):
        raw = payload.get(kunci)
        if raw is None or str(raw).strip() == "":
            raise ValidasiError("%s wajib diisi." % label, kunci)
        teks = str(raw).strip()
        if teks.lstrip("-").isdigit() is False:
            raise ValidasiError("%s harus berupa bilangan bulat." % label, kunci)
        v = int(teks)
        if v < minimum:
            raise ValidasiError("%s tidak boleh kurang dari %d." % (label, minimum), kunci)
        if v > maksimum:
            raise ValidasiError("%s terlalu besar (maksimal %d)." % (label, maksimum), kunci)
        return v

    harga = angka("harga", "Harga", 1, HARGA_MAKS)
    stok = angka("stok", "Stok", 0, STOK_MAKS)
    stok_minimum = angka("stok_minimum", "Batas minimum", 0, STOK_MAKS)

    status = (payload.get("status") or "aktif").strip()
    if status not in ("aktif", "nonaktif"):
        raise ValidasiError("Status hanya boleh 'aktif' atau 'nonaktif'.", "status")

    # Nama produk TIDAK dipaksa unik: rancangan Modul 5 tidak menetapkan
    # constraint unik untuk nama_produk, dan kantin bisa punya produk
    # bernama sama dari kategori berbeda.
    return {
        "nama_produk": nama, "kategori": kategori, "harga": harga,
        "stok": stok, "stok_minimum": stok_minimum, "status": status,
    }


# ------------------------------------------------------------------ tulis
def tambah_produk(payload):
    d = _validasi(payload)
    with transaction() as conn:
        cur = conn.execute(
            "INSERT INTO produk (nama_produk, kategori, harga, stok, stok_minimum, status)"
            " VALUES (?,?,?,?,?,?)",
            (d["nama_produk"], d["kategori"], d["harga"], d["stok"],
             d["stok_minimum"], d["status"]),
        )
        id_baru = cur.lastrowid
    return id_baru


def ubah_produk(id_produk, payload):
    if not ambil_produk(id_produk):
        raise ValidasiError("Produk tidak ditemukan.")
    d = _validasi(payload, id_dikecualikan=id_produk)
    with transaction() as conn:
        conn.execute(
            "UPDATE produk SET nama_produk=?, kategori=?, harga=?, stok=?,"
            " stok_minimum=?, status=? WHERE id_produk=?",
            (d["nama_produk"], d["kategori"], d["harga"], d["stok"],
             d["stok_minimum"], d["status"], id_produk),
        )
    return id_produk


def nonaktifkan_produk(id_produk):
    """Delete logis (FR-03). Data tetap ada agar riwayat transaksi utuh."""
    p = ambil_produk(id_produk)
    if not p:
        raise ValidasiError("Produk tidak ditemukan.")
    if p["status"] == "nonaktif":
        raise ValidasiError("Produk '%s' sudah nonaktif." % p["nama_produk"])
    with transaction() as conn:
        conn.execute("UPDATE produk SET status='nonaktif' WHERE id_produk=?", (id_produk,))
    return p["nama_produk"]


def aktifkan_produk(id_produk):
    p = ambil_produk(id_produk)
    if not p:
        raise ValidasiError("Produk tidak ditemukan.")
    with transaction() as conn:
        conn.execute("UPDATE produk SET status='aktif' WHERE id_produk=?", (id_produk,))
    return p["nama_produk"]


def jumlah_detail_terkait(id_produk):
    """Berapa baris detail transaksi yang memakai produk ini."""
    row = query_one(
        "SELECT COUNT(*) AS n FROM detail_transaksi WHERE id_produk = ?", (id_produk,)
    )
    return row["n"] if row else 0
