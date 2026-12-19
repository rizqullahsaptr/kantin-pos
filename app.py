"""Entry point aplikasi Kantin POS — Modul 7 System Development I.

Menjalankan:  python app.py   (default http://127.0.0.1:5000)
"""
import secrets

from flask import Flask, flash, redirect, url_for

import config
from routes.auth_routes import bp as auth_bp
from routes.main_routes import bp as main_bp
from routes.produk_routes import bp as produk_bp
from routes.transaksi_routes import bp as transaksi_bp


def create_app(database_path=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = config.SECRET_KEY
    app.config["DATABASE_PATH"] = str(database_path or config.DATABASE_PATH)
    # Batas ukuran request supaya payload besar tidak diproses.
    app.config["MAX_CONTENT_LENGTH"] = 256 * 1024

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(produk_bp)
    app.register_blueprint(transaksi_bp)

    @app.context_processor
    def _konteks():
        return {"nama_aplikasi": "Kantin POS"}

    @app.before_request
    def _siapkan_token_simpan():
        """Token sekali pakai untuk mencegah submit ganda."""
        from flask import request, session
        if request.endpoint == "transaksi.konfirmasi" and "token_simpan" not in session:
            session["token_simpan"] = secrets.token_hex(16)

    @app.errorhandler(404)
    def _tidak_ditemukan(_e):
        return redirect(url_for("main.dashboard"))

    @app.errorhandler(413)
    def _terlalu_besar(_e):
        flash("Data yang dikirim terlalu besar.", "error")
        return redirect(url_for("main.dashboard"))

    @app.errorhandler(500)
    def _server_error(_e):
        """R19: tangani kegagalan database atau error tak terduga lainnya."""
        import sqlite3
        if isinstance(_e.original_exception, sqlite3.OperationalError):
            return (
                "<h1>Layanan Tidak Tersedia</h1>"
                "<p>Database tidak dapat diakses. Pastikan file database tersedia "
                "dan jalur konfigurasi sudah benar, lalu coba lagi.</p>",
                503,
            )
        return (
            "<h1>Kesalahan Server</h1>"
            "<p>Terjadi kesalahan yang tidak terduga. Silakan coba lagi.</p>",
            500,
        )

    @app.template_filter("rupiah")
    def _rupiah(nilai):
        try:
            return "Rp{:,}".format(int(nilai)).replace(",", ".")
        except (TypeError, ValueError):
            return "-"

    @app.template_filter("tanggal_id")
    def _tanggal_id(nilai):
        return (nilai or "")[:16]

    return app


app = create_app()


if __name__ == "__main__":
    import db
    try:
        db.query_one("SELECT 1 AS ok")
    except Exception as e:                       # pragma: no cover
        raise SystemExit(
            "Database belum siap (%s).\nJalankan dulu:  python database/seed.py" % e
        )
    print("Kantin POS Modul 7 — http://127.0.0.1:5000")
    print("Database:", app.config["DATABASE_PATH"])
    app.run(debug=True, host="127.0.0.1", port=5000)
