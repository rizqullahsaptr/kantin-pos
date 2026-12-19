"""Service: transaksi penjualan — core module (Modul 7 Aktivitas 7).

Mengimplementasikan UC-02 (Membuat Transaksi Penjualan) dengan:
  - validasi ulang di server atas seluruh input dari browser
  - perhitungan uang di server
  - penyimpanan transaksi + detail + pengurangan stok secara ATOMIK
  - notifikasi stok menipis setelah stok berkurang
"""
from config import JUMLAH_MAKS_PER_ITEM
from db import query_all, query_one, transaction
from services.produk_service import ValidasiError


# ------------------------------------------------------------------ baca
def transaksi_terbaru(batas=5):
    return query_all(
        "SELECT t.id_transaksi, t.tanggal, t.total, t.status, p.nama AS kasir"
        " FROM transaksi t JOIN pengguna p ON p.id_pengguna = t.id_pengguna"
        " WHERE t.status = 'disimpan' ORDER BY t.id_transaksi DESC LIMIT ?", (batas,)
    )


def riwayat_transaksi(tanggal=None, dari=None, sampai=None):
    """Riwayat transaksi dengan filter periode (Modul 8 Kegiatan 5).

    tanggal : satu hari tertentu (bentuk lama, tetap didukung)
    dari/sampai : objek date, rentang TERTUTUP

    Penyaringan memakai date(tanggal) supaya seluruh jam pada tanggal akhir
    ikut terhitung, dan status dibatasi 'disimpan' agar transaksi yang
    dibatalkan tidak ikut tampil sebagai penjualan.
    """
    sql = ("SELECT t.id_transaksi, t.tanggal, t.total, t.status, p.nama AS kasir"
           " FROM transaksi t JOIN pengguna p ON p.id_pengguna = t.id_pengguna")
    where, params = ["t.status = 'disimpan'"], []

    if tanggal:
        where.append("date(t.tanggal) = date(?)")
        params.append(tanggal)
    else:
        if dari:
            where.append("date(t.tanggal) >= date(?)")
            params.append(dari.isoformat())
        if sampai:
            where.append("date(t.tanggal) <= date(?)")
            params.append(sampai.isoformat())

    sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY t.id_transaksi DESC"
    return query_all(sql, tuple(params))


def ringkasan_periode(dari=None, sampai=None):
    """Ringkasan angka untuk periode tertentu (dipakai riwayat & laporan).

    COUNT(*) menghitung BARIS HEADER transaksi, bukan baris detail, sehingga
    transaksi dengan beberapa item tidak membuat jumlahnya berlipat.
    SUM(total) memakai total yang tersimpan di header, bukan hasil JOIN.
    """
    sql = ("SELECT COUNT(*) AS jumlah_transaksi,"
           " COALESCE(SUM(t.total), 0) AS total_penjualan"
           " FROM transaksi t WHERE t.status = 'disimpan'")
    params = []
    if dari:
        sql += " AND date(t.tanggal) >= date(?)"
        params.append(dari.isoformat())
    if sampai:
        sql += " AND date(t.tanggal) <= date(?)"
        params.append(sampai.isoformat())
    return query_one(sql, tuple(params)) or {"jumlah_transaksi": 0, "total_penjualan": 0}



def detail_transaksi(id_transaksi):
    """Detail transaksi dengan harga dan nama HISTORIS.

    Sejak migrasi Modul 8, detail menyimpan nama produk dan harga satuan saat
    transaksi terjadi. Kalau kolom snapshot belum terisi (baris lama), nilai
    dihitung dari subtotal/jumlah yang memang sudah tersimpan. JOIN dibuat
    LEFT agar detail tidak hilang seandainya produk tidak lagi ditemukan.
    """
    return query_all(
        "SELECT d.id_detail, d.jumlah, d.subtotal,"
        " COALESCE(d.nama_produk_snapshot, pr.nama_produk, '(produk tidak ditemukan)')"
        "   AS nama_produk,"
        " COALESCE(d.harga_satuan,"
        "   CASE WHEN d.jumlah > 0 THEN d.subtotal / d.jumlah ELSE 0 END) AS harga"
        " FROM detail_transaksi d"
        " LEFT JOIN produk pr ON pr.id_produk = d.id_produk"
        " WHERE d.id_transaksi = ? ORDER BY d.id_detail", (id_transaksi,)
    )


def ambil_transaksi(id_transaksi):
    return query_one(
        "SELECT t.id_transaksi, t.id_pengguna, t.tanggal, t.total, t.status,"
        " p.nama AS kasir FROM transaksi t JOIN pengguna p ON p.id_pengguna = t.id_pengguna"
        " WHERE t.id_transaksi = ?", (id_transaksi,)
    )


def total_penjualan_hari_ini():
    row = query_one(
        "SELECT COALESCE(SUM(total),0) AS total FROM transaksi"
        " WHERE status='disimpan' AND date(tanggal) = date('now','localtime')"
    )
    return row["total"] if row else 0


def jumlah_transaksi_hari_ini():
    row = query_one(
        "SELECT COUNT(*) AS n FROM transaksi"
        " WHERE status='disimpan' AND date(tanggal) = date('now','localtime')"
    )
    return row["n"] if row else 0


# --------------------------------------------------------------- validasi
def _normalisasi_keranjang(keranjang):
    """Ubah input mentah dari browser menjadi daftar item tervalidasi.

    Item dengan id_produk sama digabung jumlahnya, supaya tidak ada cara
    melewati validasi stok dengan mengirim produk yang sama dua kali.
    """
    if not isinstance(keranjang, list) or not keranjang:
        raise ValidasiError("Transaksi harus memiliki minimal satu produk.")

    gabung = {}
    for baris in keranjang:
        if not isinstance(baris, dict):
            raise ValidasiError("Format item pesanan tidak dikenali.")
        raw_id = baris.get("id_produk")
        raw_jml = baris.get("jumlah")
        try:
            id_produk = int(str(raw_id).strip())
            if id_produk < 0 or id_produk > 2**31:
                raise ValueError("ID di luar rentang")
        except (TypeError, ValueError, OverflowError):
            raise ValidasiError("Produk pada pesanan tidak valid.")
        teks = str(raw_jml).strip()
        if not teks.lstrip("-").isdigit() or teks != teks.lstrip("-").lstrip("0") and teks not in ("0",):
            raise ValidasiError("Jumlah harus berupa bilangan bulat.")
        try:
            jumlah = int(teks)
        except (ValueError, OverflowError):
            raise ValidasiError("Jumlah tidak valid.")
        if jumlah <= 0:
            raise ValidasiError("Jumlah harus lebih besar dari 0.")
        if jumlah > JUMLAH_MAKS_PER_ITEM:
            raise ValidasiError("Jumlah per item terlalu besar.")
        gabung[id_produk] = gabung.get(id_produk, 0) + jumlah
        if gabung[id_produk] > JUMLAH_MAKS_PER_ITEM:
            raise ValidasiError("Total jumlah untuk satu produk terlalu besar.")
    return gabung


# ------------------------------------------------------------------ tulis
def simpan_transaksi(id_pengguna, keranjang):
    """Simpan transaksi lengkap dalam satu transaksi database.

    Mengembalikan dict {id_transaksi, total, items, notifikasi}.
    Semua validasi harga/stok dibaca ULANG dari database, bukan dari browser.
    """
    gabung = _normalisasi_keranjang(keranjang)
    notifikasi_baru = []

    with transaction() as conn:
        items, total = [], 0

        for id_produk, jumlah in gabung.items():
            row = conn.execute(
                "SELECT id_produk, nama_produk, harga, stok, stok_minimum, status"
                " FROM produk WHERE id_produk = ?", (id_produk,)
            ).fetchone()
            if not row:
                raise ValidasiError("Produk tidak ditemukan.")
            if row["status"] != "aktif":
                raise ValidasiError(
                    "Produk '%s' sudah tidak dijual." % row["nama_produk"]
                )
            if jumlah > row["stok"]:
                raise ValidasiError(
                    "Stok %s tidak mencukupi. Sisa yang bisa dipesan: %d."
                    % (row["nama_produk"], row["stok"])
                )
            # Harga dan subtotal dihitung di server dari data database.
            subtotal = row["harga"] * jumlah
            total += subtotal
            items.append({
                "id_produk": row["id_produk"], "nama_produk": row["nama_produk"],
                "jumlah": jumlah, "harga": row["harga"], "subtotal": subtotal,
                "stok_minimum": row["stok_minimum"],
            })

        # Header transaksi.
        # Tanggal ditulis eksplisit sebagai WAKTU LOKAL. Kalau kolom ini
        # dibiarkan memakai DEFAULT CURRENT_TIMESTAMP, SQLite menyimpan UTC
        # (selisih 7 jam dari WIB), sehingga transaksi pukul 00.00-07.00
        # tercatat pada tanggal sebelumnya dan tidak terhitung sebagai
        # "transaksi hari ini". Perbaikan ini ditemukan pada Modul 8.
        cur = conn.execute(
            "INSERT INTO transaksi (id_pengguna, total, status, tanggal)"
            " VALUES (?,?, 'disimpan', datetime('now','localtime'))",
            (id_pengguna, total),
        )
        id_transaksi = cur.lastrowid

        # Detail + pengurangan stok + notifikasi
        for it in items:
            # nama dan harga satuan disimpan sebagai snapshot historis, supaya
            # laporan lama tidak berubah ketika master produk diubah.
            conn.execute(
                "INSERT INTO detail_transaksi (id_transaksi, id_produk, jumlah,"
                " subtotal, nama_produk_snapshot, harga_satuan)"
                " VALUES (?,?,?,?,?,?)",
                (id_transaksi, it["id_produk"], it["jumlah"], it["subtotal"],
                 it["nama_produk"], it["harga"]),
            )
            conn.execute(
                "UPDATE produk SET stok = stok - ? WHERE id_produk = ?",
                (it["jumlah"], it["id_produk"]),
            )
            sisa = conn.execute(
                "SELECT stok FROM produk WHERE id_produk = ?", (it["id_produk"],)
            ).fetchone()["stok"]

            # BR-05: notifikasi hanya bila stok DI BAWAH batas minimum.
            if sisa < it["stok_minimum"]:
                pesan = ("Stok %s tersisa %d, di bawah batas minimum %d"
                         % (it["nama_produk"], sisa, it["stok_minimum"]))
                ada = conn.execute(
                    "SELECT 1 FROM notifikasi_stok WHERE id_produk = ? AND pesan = ?"
                    " AND status_baca = 'belum'", (it["id_produk"], pesan)
                ).fetchone()
                if not ada:
                    conn.execute(
                        "INSERT INTO notifikasi_stok (id_produk, pesan, status_baca,"
                        " tanggal) VALUES (?,?, 'belum', datetime('now','localtime'))",
                        (it["id_produk"], pesan)
                    )
                    notifikasi_baru.append(pesan)

        kode = "TR-%04d" % id_transaksi

    return {
        "id_transaksi": id_transaksi, "kode": kode, "total": total,
        "items": items, "notifikasi": notifikasi_baru,
    }
