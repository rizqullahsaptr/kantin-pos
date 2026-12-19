"""Routes: autentikasi — login, logout, proteksi halaman (Aktivitas 4)."""
from functools import wraps

from flask import (Blueprint, flash, redirect, render_template, request,
                   session, url_for)

from services.auth_service import login as auth_login

bp = Blueprint("auth", __name__)


def pengguna_aktif():
    return session.get("pengguna")


def login_diperlukan(fn):
    """Proteksi di sisi server. Setiap request diperiksa, bukan hanya tampilan."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not pengguna_aktif():
            flash("Silakan masuk terlebih dahulu.", "error")
            return redirect(url_for("auth.halaman_login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper


def kasir_diperlukan(fn):
    @login_diperlukan
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if pengguna_aktif()["role"] != "kasir":
            flash("Transaksi penjualan hanya dapat dilakukan oleh Kasir.", "error")
            return redirect(url_for("main.dashboard"))
        return fn(*args, **kwargs)
    return wrapper


def pemilik_diperlukan(fn):
    """Proteksi role. Kasir tidak boleh mengelola produk (BR-03).

    Diterapkan di server, sehingga menembak URL langsung pun tetap ditolak.
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        u = pengguna_aktif()
        if not u:
            flash("Silakan masuk terlebih dahulu.", "error")
            return redirect(url_for("auth.halaman_login", next=request.path))
        if u["role"] != "pemilik":
            flash("Halaman ini hanya dapat diakses oleh Pemilik.", "error")
            return redirect(url_for("main.dashboard"))
        return fn(*args, **kwargs)
    return wrapper


@bp.route("/login", methods=["GET", "POST"])
def halaman_login():
    if pengguna_aktif():
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        if not username or not password:
            flash("Data belum lengkap. Username dan kata sandi wajib diisi.", "error")
            return render_template("login.html", username=username), 400

        u = auth_login(username, password)
        if not u:
            # Pesan tidak membedakan "username salah" dan "password salah".
            flash("Username atau kata sandi tidak sesuai.", "error")
            return render_template("login.html", username=username), 401

        session.clear()
        session["pengguna"] = u
        session.permanent = False
        tujuan = request.args.get("next") or url_for("main.dashboard")
        if not tujuan.startswith("/"):
            tujuan = url_for("main.dashboard")
        return redirect(tujuan)

    return render_template("login.html", username="")


@bp.route("/logout", methods=["POST", "GET"])
def logout():
    session.clear()
    flash("Anda telah keluar dari sistem.", "sukses")
    return redirect(url_for("auth.halaman_login"))
