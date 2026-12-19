# -*- coding: utf-8 -*-
"""Helper periode tanggal untuk filter dan laporan (Modul 8 Kegiatan 5 & 7).

Semua tanggal di aplikasi ini disimpan dan disaring dalam WAKTU LOKAL mesin
(Asia/Jakarta pada mesin praktikum). Alasannya dibahas di bawah.

Kenapa perlu helper terpisah:
  - Filter periode dipakai di dua tempat (Riwayat Transaksi dan Laporan
    Penjualan). Kalau parsing tanggal ditulis dua kali, perilaku pada input
    tidak valid bisa berbeda antar halaman.
  - Semua pesan kesalahan dibuat di satu tempat supaya konsisten.

Batas periode memakai rentang TERTUTUP: dari <= tanggal <= sampai, dan
disaring dengan date(tanggal) sehingga seluruh jam pada tanggal terakhir
ikut terhitung. Tanpa date(), transaksi pukul 14.00 pada tanggal akhir akan
hilang karena dianggap lebih besar dari 'YYYY-MM-DD 00:00:00'.
"""
from datetime import date, timedelta

FORMAT_TANGGAL = "%Y-%m-%d"

PESAN_FORMAT = ("Format tanggal tidak dikenali. Gunakan format YYYY-MM-DD, "
                "misalnya 2026-10-19.")
PESAN_URUTAN = ("Tanggal awal tidak boleh melewati tanggal akhir. "
                "Periksa kembali periode yang dipilih.")


def parse_tanggal(teks):
    """Ubah 'YYYY-MM-DD' menjadi date. Mengembalikan None bila kosong.

    Melempar ValueError dengan pesan yang aman ditampilkan bila format salah.
    """
    teks = (teks or "").strip()
    if not teks:
        return None
    # fromisoformat menerima '2026-10-19' dan juga '2026-10-19T...'; kita
    # batasi supaya hanya bentuk tanggal yang diterima.
    if len(teks) != 10 or teks[4] != "-" or teks[7] != "-":
        raise ValueError(PESAN_FORMAT)
    try:
        return date.fromisoformat(teks)
    except ValueError:
        raise ValueError(PESAN_FORMAT)


def rentang(dari_teks=None, sampai_teks=None):
    """Validasi periode. Mengembalikan (dari, sampai, error).

    dari/sampai berupa objek date atau None. error berupa pesan siap tampil
    atau None bila periode valid.
    """
    try:
        dari = parse_tanggal(dari_teks)
        sampai = parse_tanggal(sampai_teks)
    except ValueError as e:
        return None, None, str(e)

    if dari and sampai and dari > sampai:
        return dari, sampai, PESAN_URUTAN
    return dari, sampai, None


def label(dari, sampai):
    """Label periode untuk ditampilkan pada laporan."""
    if dari and sampai:
        if dari == sampai:
            return "%s" % _tgl_id(dari)
        return "%s sampai %s" % (_tgl_id(dari), _tgl_id(sampai))
    if dari:
        return "sejak %s" % _tgl_id(dari)
    if sampai:
        return "sampai %s" % _tgl_id(sampai)
    return "seluruh periode"


BULAN_ID = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
            "Agustus", "September", "Oktober", "November", "Desember"]


def _tgl_id(d):
    return "%d %s %d" % (d.day, BULAN_ID[d.month - 1], d.year)


def tanggal_indonesia(d):
    """Nama tanggal bahasa Indonesia, misalnya '19 Oktober 2026'."""
    return _tgl_id(d)


def preset(nama, hari_ini=None):
    """Periode siap pakai: hari_ini, minggu_ini, bulan_ini.

    Minggu dihitung mulai Senin, mengikuti kebiasaan kalender Indonesia.
    Mengembalikan (dari, sampai) sebagai objek date.
    """
    hari_ini = hari_ini or date.today()
    if nama == "hari_ini":
        return hari_ini, hari_ini
    if nama == "minggu_ini":
        awal = hari_ini - timedelta(days=hari_ini.weekday())
        return awal, hari_ini
    if nama == "bulan_ini":
        return hari_ini.replace(day=1), hari_ini
    return None, None
