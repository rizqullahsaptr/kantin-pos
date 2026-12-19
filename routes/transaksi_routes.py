"""Routes: core module — transaksi penjualan (Aktivitas 7, UC-02)."""
from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   session, url_for)

from routes.auth_routes import kasir_diperlukan, login_diperlukan, pengguna_aktif
from services import produk_service, transaksi_service
from services.produk_service import ValidasiError

bp = Blueprint("transaksi", __name__, url_prefix="/transaksi")

KUNCI_KERANJANG = "keranjang"


# ------------------------------------------------------------- keranjang
def _keranjang():
    """Keranjang disimpan di session — belum transaksi permanen (BR-04)."""
    return session.get(KUNCI_KERANJANG, [])


def _simpan_keranjang(isi):
    session[KUNCI_KERANJANG] = isi
    session.modified = True


def _hitung_total(isi):
    return sum(b["subtotal"] for b in isi)


def _produk_untuk_dipilih():
    return produk_service.daftar_produk(hanya_aktif=True)


def _kembali_item(id_produk=None):
    asal = request.form.get("asal")
    if asal == "detail" and id_produk is not None:
        return redirect(url_for("transaksi.detail_produk", id_produk=id_produk))
    if asal == "pesanan":
        return redirect(url_for("transaksi.pesanan"))
    return redirect(url_for("transaksi.baru"))


@bp.route("/baru")
@kasir_diperlukan
def baru():
    return render_template(
        "transaksi/baru.html",
        pengguna=pengguna_aktif(),
        produk=_produk_untuk_dipilih(),
        keranjang=_keranjang(),
        total=_hitung_total(_keranjang()),
    )


@bp.route("/produk/<int:id_produk>")
@kasir_diperlukan
def detail_produk(id_produk):
    produk = produk_service.ambil_produk(id_produk)
    if not produk or produk["status"] != "aktif":
        abort(404)
    jumlah = sum(item["jumlah"] for item in _keranjang() if item["id_produk"] == id_produk)
    return render_template("transaksi/detail.html", pengguna=pengguna_aktif(),
                           produk=produk, jumlah=jumlah, tersedia=max(produk["stok"] - jumlah, 0))


@bp.route("/pesanan")
@kasir_diperlukan
def pesanan():
    isi = _keranjang()
    return render_template("transaksi/pesanan.html", pengguna=pengguna_aktif(),
                           keranjang=isi, total=_hitung_total(isi))


@bp.route("/tambah", methods=["POST"])
@kasir_diperlukan
def tambah_item():
    raw_id = request.form.get("id_produk")
    raw_jml = (request.form.get("jumlah") or "").strip()

    try:
        id_produk = int(str(raw_id).strip())
        if id_produk < 0 or id_produk > 2**31:
            raise ValueError("ID di luar rentang")
    except (TypeError, ValueError, OverflowError):
        flash("Produk yang dipilih tidak valid.", "error")
        return redirect(url_for("transaksi.baru"))

    if not raw_jml.lstrip("-").isdigit() or raw_jml != raw_jml.lstrip("-").lstrip("0") and raw_jml not in ("0",):
        flash("Jumlah harus berupa angka bulat.", "error")
        return redirect(url_for("transaksi.baru"))

    try:
        jumlah = int(raw_jml)
    except (ValueError, OverflowError):
        flash("Jumlah tidak valid.", "error")
        return redirect(url_for("transaksi.baru"))
    if jumlah <= 0:
        flash("Jumlah harus lebih besar dari 0.", "error")
        return redirect(url_for("transaksi.baru"))

    p = produk_service.ambil_produk(id_produk)
    if not p:
        flash("Produk tidak ditemukan.", "error")
        return redirect(url_for("transaksi.baru"))
    if p["status"] != "aktif":
        flash("Produk '%s' sudah tidak dijual." % p["nama_produk"], "error")
        return redirect(url_for("transaksi.baru"))

    isi = _keranjang()
    sudah = sum(b["jumlah"] for b in isi if b["id_produk"] == id_produk)
    if sudah + jumlah > p["stok"]:
        flash("Stok %s tidak mencukupi. Sisa yang bisa dipesan: %d."
              % (p["nama_produk"], max(p["stok"] - sudah, 0)), "error")
        return _kembali_item(id_produk)

    for b in isi:
        if b["id_produk"] == id_produk:
            b["jumlah"] += jumlah
            b["subtotal"] = b["harga"] * b["jumlah"]
            break
    else:
        isi.append({
            "id_produk": p["id_produk"], "nama_produk": p["nama_produk"],
            "harga": p["harga"], "jumlah": jumlah, "subtotal": p["harga"] * jumlah,
        })

    _simpan_keranjang(isi)
    flash("%s ditambahkan ke pesanan." % p["nama_produk"], "sukses")
    return _kembali_item(id_produk)


@bp.route("/kurangi/<int:id_produk>", methods=["POST"])
@kasir_diperlukan
def kurangi_item(id_produk):
    isi = _keranjang()
    for index, item in enumerate(isi):
        if item["id_produk"] != id_produk:
            continue
        if item["jumlah"] == 1:
            isi.pop(index)
        else:
            item["jumlah"] -= 1
            item["subtotal"] = item["harga"] * item["jumlah"]
        _simpan_keranjang(isi)
        break
    return _kembali_item(id_produk)


@bp.route("/hapus/<int:idx>", methods=["POST"])
@kasir_diperlukan
def hapus_item(idx):
    isi = _keranjang()
    if 0 <= idx < len(isi):
        nama = isi.pop(idx)["nama_produk"]
        _simpan_keranjang(isi)
        flash("%s dihapus dari pesanan." % nama, "sukses")
    return _kembali_item()


@bp.route("/batal", methods=["POST"])
@kasir_diperlukan
def batal():
    """BR-04: pembatalan hanya sebelum tersimpan. Stok tidak tersentuh."""
    _simpan_keranjang([])
    flash("Transaksi dibatalkan. Stok tidak berubah.", "sukses")
    return _kembali_item()


# ------------------------------------------------------------ konfirmasi
@bp.route("/konfirmasi")
@kasir_diperlukan
def konfirmasi():
    isi = _keranjang()
    if not isi:
        flash("Transaksi harus memiliki minimal satu produk.", "error")
        return redirect(url_for("transaksi.baru"))
    return render_template(
        "transaksi/konfirmasi.html",
        pengguna=pengguna_aktif(), keranjang=isi, total=_hitung_total(isi),
    )


@bp.route("/simpan", methods=["POST"])
@kasir_diperlukan
def simpan():
    """Penyimpanan atomik. Submit ulang tidak membuat transaksi ganda."""
    isi = _keranjang()
    if not isi:
        flash("Transaksi harus memiliki minimal satu produk.", "error")
        return redirect(url_for("transaksi.baru"))

    token = session.pop("token_simpan", None)
    if not token or token != request.form.get("token"):
        flash("Transaksi ini sudah diproses. Tidak ada transaksi ganda yang dibuat.", "error")
        return redirect(url_for("transaksi.baru"))

    try:
        hasil = transaksi_service.simpan_transaksi(
            pengguna_aktif()["id_pengguna"],
            [{"id_produk": b["id_produk"], "jumlah": b["jumlah"]} for b in isi],
        )
    except ValidasiError as e:
        flash(e.pesan, "error")
        return redirect(url_for("transaksi.konfirmasi"))

    _simpan_keranjang([])
    for pesan in hasil["notifikasi"]:
        flash(pesan, "peringatan")
    return redirect(url_for("transaksi.bukti", id_transaksi=hasil["id_transaksi"]))


@bp.route("/bukti/<int:id_transaksi>")
@login_diperlukan
def bukti(id_transaksi):
    """Bukti transaksi dibaca dari database, bukan data hardcoded."""
    t = transaksi_service.ambil_transaksi(id_transaksi)
    if not t or t["status"] != "disimpan":
        flash("Transaksi tidak ditemukan.", "error")
        return redirect(url_for("main.riwayat"))
    return render_template(
        "transaksi/bukti.html",
        pengguna=pengguna_aktif(), transaksi=t,
        detail=transaksi_service.detail_transaksi(id_transaksi),
    )
