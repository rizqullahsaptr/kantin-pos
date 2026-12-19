"""Routes: CRUD Produk — master (Aktivitas 5). Khusus Pemilik (BR-03)."""
from flask import (Blueprint, flash, redirect, render_template, request,
                   url_for)

from routes.auth_routes import pemilik_diperlukan, pengguna_aktif
from services import produk_service
from services.produk_service import ValidasiError

bp = Blueprint("produk", __name__, url_prefix="/produk")


@bp.route("/")
@pemilik_diperlukan
def daftar():
    return render_template(
        "produk/daftar.html",
        pengguna=pengguna_aktif(),
        produk=produk_service.daftar_produk(),
    )


@bp.route("/baru", methods=["GET", "POST"])
@pemilik_diperlukan
def baru():
    if request.method == "POST":
        try:
            id_baru = produk_service.tambah_produk(request.form)
            flash("Produk berhasil ditambahkan.", "sukses")
            return redirect(url_for("produk.daftar", sorot=id_baru))
        except ValidasiError as e:
            flash(e.pesan, "error")
            return render_template(
                "produk/form.html", pengguna=pengguna_aktif(), mode="baru",
                produk=request.form, galat=e.pesan, field_galat=e.field,
            ), 400
    return render_template(
        "produk/form.html", pengguna=pengguna_aktif(), mode="baru",
        produk={}, galat=None, field_galat=None,
    )


@bp.route("/<int:id_produk>/ubah", methods=["GET", "POST"])
@pemilik_diperlukan
def ubah(id_produk):
    p = produk_service.ambil_produk(id_produk)
    if not p:
        flash("Produk tidak ditemukan.", "error")
        return redirect(url_for("produk.daftar"))

    if request.method == "POST":
        try:
            produk_service.ubah_produk(id_produk, request.form)
            flash("Data produk berhasil diperbarui.", "sukses")
            return redirect(url_for("produk.daftar", sorot=id_produk))
        except ValidasiError as e:
            flash(e.pesan, "error")
            return render_template(
                "produk/form.html", pengguna=pengguna_aktif(), mode="ubah",
                produk=request.form, id_produk=id_produk, galat=e.pesan,
                field_galat=e.field,
            ), 400

    return render_template(
        "produk/form.html", pengguna=pengguna_aktif(), mode="ubah",
        produk=p, id_produk=id_produk, galat=None, field_galat=None,
    )


@bp.route("/<int:id_produk>/nonaktifkan", methods=["POST"])
@pemilik_diperlukan
def nonaktifkan(id_produk):
    """Delete logis (FR-03). Produk tidak dihapus dari database."""
    try:
        nama = produk_service.nonaktifkan_produk(id_produk)
        flash("Produk '%s' dinonaktifkan (tidak dihapus)." % nama, "sukses")
    except ValidasiError as e:
        flash(e.pesan, "error")
    return redirect(url_for("produk.daftar", sorot=id_produk))


@bp.route("/<int:id_produk>/aktifkan", methods=["POST"])
@pemilik_diperlukan
def aktifkan(id_produk):
    try:
        nama = produk_service.aktifkan_produk(id_produk)
        flash("Produk '%s' diaktifkan kembali." % nama, "sukses")
    except ValidasiError as e:
        flash(e.pesan, "error")
    return redirect(url_for("produk.daftar", sorot=id_produk))
