"""Safe local runner: refuses missing DB instead of creating an empty SQLite file."""
import argparse
import os
from pathlib import Path
import secrets
import sqlite3


def main():
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description='Kantin POS UAS')
    parser.add_argument('--db', type=Path, default=root / 'database' / 'kantin_pos.db')
    parser.add_argument('--port', type=int, default=5070)
    args = parser.parse_args()
    path = args.db.resolve()
    if not path.is_file():
        parser.error('Database tidak ditemukan. Gunakan DB demo paket; jangan seed/reset DB kerja.')
    with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as conn:
        if conn.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            parser.error('Database gagal integrity_check; gunakan backup yang sah.')
        cols = {r[1] for r in conn.execute('PRAGMA table_info(detail_transaksi)')}
        if not {'nama_produk_snapshot', 'harga_satuan'}.issubset(cols):
            parser.error('Skema belum Modul 8; backup dan jalankan migrasi resmi pada salinan.')
    os.environ['KANTIN_DB'] = str(path)
    os.environ.setdefault('KANTIN_SECRET_KEY', secrets.token_hex(32))
    from app import create_app
    app = create_app()
    print('Kantin POS UAS · http://127.0.0.1:%d' % args.port, flush=True)
    app.run(host='127.0.0.1', port=args.port, debug=False, use_reloader=False)


if __name__ == '__main__':
    main()
