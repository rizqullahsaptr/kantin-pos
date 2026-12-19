"""Routes: dashboard, stok, riwayat, laporan.

Modul 7 menyediakan dashboard, stok, dan riwayat. Modul 8 menambahkan
filter periode pada riwayat serta halaman Laporan Penjualan untuk Pemilik.
"""
from datetime import date, timedelta

from flask import Blueprint, flash, render_template, request

from routes.auth_routes import login_diperlukan, pemilik_diperlukan, pengguna_aktif
from services import laporan_service, periode, produk_service, transaksi_service

bp = Blueprint("main", __name__)

PRESET_LAPORAN = [
    ("hari_ini", "Hari Ini"),
    ("minggu_ini", "Minggu Ini"),
    ("bulan_ini", "Bulan Ini"),
]


@bp.route("/")
@login_diperlukan
def dashboard():
    """Tiga indikator utama, daftar transaksi terbaru, dan peringatan stok.

    Semua angka dibaca dari database. Jumlah transaksi dihitung dari baris
    header (bukan baris detail), sehingga transaksi multi-item tidak membuat
    hitungan berlipat.
    """
    pengguna = pengguna_aktif()
    hari_ini = date.today()
    harian, terlaris = [], []
    if pengguna["role"] == "pemilik":
        awal = hari_ini - timedelta(days=6)
        rekap = {item["hari"]: item["total"] for item in laporan_service.per_hari(awal, hari_ini)}
        for offset in range(7):
            hari = awal + timedelta(days=offset)
            harian.append({"label": hari.strftime("%d/%m"), "total": rekap.get(hari.isoformat(), 0)})
        terlaris = laporan_service.produk_terlaris()
    return render_template(
        "dashboard.html",
        pengguna=pengguna,
        jumlah_transaksi=transaksi_service.jumlah_transaksi_hari_ini(),
        total_penjualan=transaksi_service.total_penjualan_hari_ini(),
        stok_rendah=produk_service.produk_stok_rendah(),
        transaksi_terbaru=transaksi_service.transaksi_terbaru(5),
        hari_ini=periode.tanggal_indonesia(hari_ini),
        harian=harian,
        terlaris=terlaris,
    )


@bp.route("/stok")
@login_diperlukan
def stok():
    kata_kunci = (request.args.get("q") or "").strip()
    return render_template(
        "stok.html",
        pengguna=pengguna_aktif(),
        produk=produk_service.daftar_produk(kata_kunci=kata_kunci or None),
        kata_kunci=kata_kunci,
    )


@bp.route("/riwayat")
@login_diperlukan
def riwayat():
    """Riwayat transaksi dengan filter periode (Modul 8 Kegiatan 5).

    Tanggal tidak valid atau urutan terbalik tidak membuat halaman error;
    sistem menampilkan pesan yang jelas lalu kembali menampilkan daftar
    tanpa filter periode.
    """
    dari_teks = (request.args.get("dari") or "").strip()
    sampai_teks = (request.args.get("sampai") or "").strip()
    dari, sampai, galat = periode.rentang(dari_teks, sampai_teks)

    if galat:
        flash(galat, "error")
        dari = sampai = None
        dari_teks = sampai_teks = ""

    daftar = transaksi_service.riwayat_transaksi(dari=dari, sampai=sampai)
    for t in daftar:
        t["items"] = transaksi_service.detail_transaksi(t["id_transaksi"])

    return render_template(
        "riwayat.html",
        pengguna=pengguna_aktif(),
        daftar=daftar,
        dari=dari_teks,
        sampai=sampai_teks,
        ringkasan=transaksi_service.ringkasan_periode(dari, sampai),
        label_periode=periode.label(dari, sampai),
        ada_filter=bool(dari or sampai),
    )


@bp.route("/laporan")
@pemilik_diperlukan
def laporan():
    """Laporan Penjualan untuk Pemilik (UC-07 / FR-10).

    Dibatasi pemilik_diperlukan, sehingga Kasir yang menembak URL langsung
    tetap ditolak di server, bukan hanya disembunyikan menunya.
    """
    pilihan = (request.args.get("periode") or "bulan_ini").strip()
    dari_teks = (request.args.get("dari") or "").strip()
    sampai_teks = (request.args.get("sampai") or "").strip()

    if pilihan == "kustom":
        dari, sampai, galat = periode.rentang(dari_teks, sampai_teks)
        if galat:
            flash(galat, "error")
            dari = sampai = None
            pilihan = "semua"
    elif pilihan == "semua":
        dari = sampai = None
    else:
        if pilihan not in dict(PRESET_LAPORAN):
            pilihan = "bulan_ini"
        dari, sampai = periode.preset(pilihan)

    return render_template(
        "laporan.html",
        pengguna=pengguna_aktif(),
        pilihan=pilihan,
        preset=PRESET_LAPORAN,
        dari=dari_teks if pilihan == "kustom" else (dari.isoformat() if dari else ""),
        sampai=sampai_teks if pilihan == "kustom" else (sampai.isoformat() if sampai else ""),
        label_periode=periode.label(dari, sampai),
        ringkasan=laporan_service.ringkasan(dari, sampai),
        per_hari=laporan_service.per_hari(dari, sampai),
        daftar=laporan_service.daftar_transaksi(dari, sampai, batas=50),
        terlaris=laporan_service.produk_terlaris(dari, sampai, batas=5),
        rekap_kasir=laporan_service.rekap_kasir(dari, sampai),
    )
