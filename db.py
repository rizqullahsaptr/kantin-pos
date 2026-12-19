"""Akses database — satu tempat untuk koneksi dan helper query.

Poin penting Modul 7 Aktivitas 3: foreign key diaktifkan pada SETIAP
koneksi (SQLite mematikannya secara default), dan koneksi tidak dibuka
ulang secara sembarangan.

Perbaikan Modul 9 (R18/R19):
  - connect() membaca DATABASE_PATH dari Flask current_app.config jika
    tersedia, sehingga create_app(database_path=...) benar-benar dipatuhi.
  - OperationalError saat database tidak bisa dibuka ditangkap oleh
    error handler aplikasi (lihat app.py), bukan menjadi traceback 500.
"""
import sqlite3
from contextlib import contextmanager

import config as _config


def _resolve_path():
    """Ambil path database aktif: Flask config > env/config default."""
    try:
        from flask import current_app
        return current_app.config["DATABASE_PATH"]
    except (ImportError, RuntimeError, KeyError):
        return str(_config.DATABASE_PATH)


def connect():
    """Buka koneksi baru dengan foreign key aktif."""
    conn = sqlite3.connect(_resolve_path(), isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def query_all(sql, params=()):
    conn = connect()
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def query_one(sql, params=()):
    conn = connect()
    try:
        row = conn.execute(sql, params).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


@contextmanager
def transaction():
    """Transaksi database dengan commit/rollback otomatis.

    Memakai BEGIN IMMEDIATE agar kunci tulis diambil sejak awal, sehingga
    validasi stok di dalam blok ini tidak bisa disalip proses lain.
    """
    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()
