# -*- coding: utf-8 -*-
"""Service: Laporan Penjualan (Modul 8 Kegiatan 7, UC-07 / FR-10).

Laporan ini untuk Pemilik. Semua angka berasal dari database, bukan dari
tampilan. Aturan yang dijaga:

1. Jumlah transaksi dihitung dari BARIS HEADER (transaksi), bukan baris
   detail. Satu transaksi dengan lima item tetap dihitung satu.
2. Total penjualan memakai transaksi.total yang tersimpan, bukan
   SUM(detail.subtotal) hasil JOIN. JOIN header-detail akan menggandakan
   total header sebanyak jumlah detail.
3. Hanya transaksi berstatus 'disimpan' yang dihitung sebagai penjualan.
   Status 'dibatalkan' bukan penjualan.
4. Harga dan nama pada laporan mengikuti snapshot saat transaksi terjadi,
   sehingga mengubah harga master tidak mengubah laporan lama.
5. Periode kosong menghasilkan 0 dan daftar kosong, bukan angka contoh.
"""
from db import query_all, query_one


# --------------------------------------------------------------- ringkasan
def ringkasan(dari=None, sampai=None):
    """Angka utama laporan untuk periode tertentu."""
    where = ["t.status = 'disimpan'"]
    params = []
    if dari:
        where.append("date(t.tanggal) >= date(?)")
        params.append(dari.isoformat())
    if sampai:
        where.append("date(t.tanggal) <= date(?)")
        params.append(sampai.isoformat())
    klausa = " AND ".join(where)

    header = query_one(
        "SELECT COUNT(*) AS jumlah_transaksi,"
        "       COALESCE(SUM(t.total), 0) AS total_penjualan"
        " FROM transaksi t WHERE " + klausa, tuple(params)
    ) or {"jumlah_transaksi": 0, "total_penjualan": 0}

    # Item terjual dihitung dari detail, tetapi dibatasi pada transaksi
    # berstatus disimpan dalam periode yang sama.
    item = query_one(
        "SELECT COALESCE(SUM(d.jumlah), 0) AS jumlah_item,"
        "       COUNT(DISTINCT d.id_produk) AS jenis_produk"
        " FROM detail_transaksi d JOIN transaksi t ON t.id_transaksi = d.id_transaksi"
        " WHERE " + klausa, tuple(params)
    ) or {"jumlah_item": 0, "jenis_produk": 0}

    n = header["jumlah_transaksi"]
    total = header["total_penjualan"]
    return {
        "jumlah_transaksi": n,
        "total_penjualan": total,
        "rata_rata": (total // n) if n else 0,
        "jumlah_item": item["jumlah_item"],
        "jenis_produk": item["jenis_produk"],
    }


# ------------------------------------------------------------------ rincian
def per_hari(dari=None, sampai=None):
    """Rekap penjualan per tanggal dalam periode."""
    where = ["t.status = 'disimpan'"]
    params = []
    if dari:
        where.append("date(t.tanggal) >= date(?)")
        params.append(dari.isoformat())
    if sampai:
        where.append("date(t.tanggal) <= date(?)")
        params.append(sampai.isoformat())
    return query_all(
        "SELECT date(t.tanggal) AS hari, COUNT(*) AS jumlah_transaksi,"
        "       SUM(t.total) AS total"
        " FROM transaksi t WHERE " + " AND ".join(where) +
        " GROUP BY date(t.tanggal) ORDER BY hari DESC", tuple(params)
    )


def daftar_transaksi(dari=None, sampai=None, batas=None):
    """Daftar transaksi pada periode, terbaru lebih dulu."""
    where = ["t.status = 'disimpan'"]
    params = []
    if dari:
        where.append("date(t.tanggal) >= date(?)")
        params.append(dari.isoformat())
    if sampai:
        where.append("date(t.tanggal) <= date(?)")
        params.append(sampai.isoformat())
    sql = ("SELECT t.id_transaksi, t.tanggal, t.total, p.nama AS kasir,"
           "       (SELECT COUNT(*) FROM detail_transaksi d"
           "         WHERE d.id_transaksi = t.id_transaksi) AS jumlah_item"
           " FROM transaksi t JOIN pengguna p ON p.id_pengguna = t.id_pengguna"
           " WHERE " + " AND ".join(where) + " ORDER BY t.id_transaksi DESC")
    if batas:
        sql += " LIMIT ?"
        params.append(batas)
    return query_all(sql, tuple(params))


def produk_terlaris(dari=None, sampai=None, batas=5):
    """Peringkat produk berdasarkan jumlah terjual (FR-11, UC-08).

    Dikelompokkan per id_produk supaya produk yang sama tidak terpecah.
    Nama diambil dari snapshot terbaru pada periode itu; kalau snapshot belum
    ada (baris lama), dipakai nama master.
    """
    where = ["t.status = 'disimpan'"]
    params = []
    if dari:
        where.append("date(t.tanggal) >= date(?)")
        params.append(dari.isoformat())
    if sampai:
        where.append("date(t.tanggal) <= date(?)")
        params.append(sampai.isoformat())
    params.append(batas)
    return query_all(
        "SELECT d.id_produk,"
        "       COALESCE(MAX(d.nama_produk_snapshot), pr.nama_produk, '?') AS nama_produk,"
        "       SUM(d.jumlah) AS jumlah_terjual,"
        "       SUM(d.subtotal) AS total_penjualan,"
        "       COUNT(DISTINCT d.id_transaksi) AS jumlah_transaksi"
        " FROM detail_transaksi d"
        " JOIN transaksi t ON t.id_transaksi = d.id_transaksi"
        " LEFT JOIN produk pr ON pr.id_produk = d.id_produk"
        " WHERE " + " AND ".join(where) +
        " GROUP BY d.id_produk ORDER BY jumlah_terjual DESC, total_penjualan DESC"
        " LIMIT ?", tuple(params)
    )


def rekap_kasir(dari=None, sampai=None):
    """Siapa yang melayani transaksi pada periode ini."""
    where = ["t.status = 'disimpan'"]
    params = []
    if dari:
        where.append("date(t.tanggal) >= date(?)")
        params.append(dari.isoformat())
    if sampai:
        where.append("date(t.tanggal) <= date(?)")
        params.append(sampai.isoformat())
    return query_all(
        "SELECT p.nama AS kasir, COUNT(*) AS jumlah_transaksi, SUM(t.total) AS total"
        " FROM transaksi t JOIN pengguna p ON p.id_pengguna = t.id_pengguna"
        " WHERE " + " AND ".join(where) +
        " GROUP BY p.id_pengguna ORDER BY total DESC", tuple(params)
    )
