"""Penampil baca-saja untuk database Kantin POS UAS di komputer lokal."""
from contextlib import closing
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sqlite3
from urllib.parse import parse_qs, urlencode, urlsplit


DATABASE = Path(__file__).resolve().parent / "database" / "kantin_pos.db"
TABLES = {
    "produk": ("id_produk", "nama_produk", "kategori", "harga", "stok", "stok_minimum", "status"),
    "transaksi": ("id_transaksi", "id_pengguna", "tanggal", "total", "status"),
    "detail_transaksi": ("id_detail", "id_transaksi", "id_produk", "nama_produk_snapshot", "jumlah", "harga_satuan", "subtotal"),
    "notifikasi_stok": ("id_notifikasi", "id_produk", "tanggal", "pesan", "status_baca"),
    "pengguna": ("id_pengguna", "nama", "role"),
}
PAGE_SIZE = 40
CSS = """
:root{font:15px/1.45 system-ui,sans-serif;color:#2d241f;background:#faf8f5}
*{box-sizing:border-box}
body{margin:0}
a{color:#763823;text-underline-offset:3px}
.wrap{max-width:1280px;margin:auto;padding:clamp(14px,3vw,36px)}
header{display:flex;justify-content:space-between;align-items:center;gap:9px;flex-wrap:wrap}
h1{font-size:clamp(24px,4vw,34px);letter-spacing:-.04em;margin:0}
h2{font-size:20px;margin:0}
p{margin:0;color:#625046}
.tag{border:1px solid #ddbdaa;border-radius:999px;background:#f7eadd;padding:5px 10px;font-size:13px}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:18px 0}
nav a,.pages a{display:inline-flex;align-items:center;min-height:44px;padding:6px 11px;border:1px solid #e2c9ba;border-radius:9px;background:#fff;text-decoration:none}
nav a[aria-current]{background:#f7e8dc;border-color:#aa7357;font-weight:680}
.card{background:#fff;border:1px solid #dec9bb;border-radius:13px;overflow:hidden;margin-bottom:13px}
.card h2{padding:13px 15px}
.scroll{overflow:auto}
table{width:100%;border-collapse:collapse;text-align:left;font-variant-numeric:tabular-nums}
th,td{padding:9px 13px;border-top:1px solid #f0e6df;vertical-align:top}
th{background:#f8f1eb;color:#614d41;font-size:13px;white-space:nowrap}
td{overflow-wrap:break-word;min-width:64px}
td.num{text-align:right;white-space:nowrap}
code{font-size:12px}
.pages{padding:12px 15px;display:flex;align-items:center;gap:9px;flex-wrap:wrap}
.links{padding:0 15px 15px}
@media(max-width:520px){th,td{padding:8px 10px}}
"""


def page_link(table, page=1):
    return "/?" + urlencode({"tabel": table, "halaman": page})


def render_table(conn, table, page):
    cols = TABLES[table]
    total = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
    last_page = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(page, last_page)
    projection = ", ".join(f'"{col}"' for col in cols)
    rows = conn.execute(
        f'SELECT {projection} FROM "{table}" ORDER BY "{cols[0]}" DESC LIMIT ? OFFSET ?',
        (PAGE_SIZE, (page - 1) * PAGE_SIZE),
    ).fetchall()
    headings = "".join(f'<th scope="col">{col}</th>' for col in cols)
    records = []
    for row in rows:
        cells = []
        for value in row:
            style = ' class="num"' if isinstance(value, (int, float)) else ""
            text = "—" if value is None else escape(str(value))
            cells.append(f"<td{style}>{text}</td>")
        records.append("<tr>" + "".join(cells) + "</tr>")
    if not records:
        records.append(f'<tr><td colspan="{len(cols)}">Tabel belum berisi data.</td></tr>')
    previous = f'<a href="{escape(page_link(table, page - 1))}">Sebelumnya</a>' if page > 1 else ""
    following = f'<a href="{escape(page_link(table, page + 1))}">Berikutnya</a>' if page < last_page else ""
    return f"""<section class="card" aria-labelledby="rows-title">
      <h2 id="rows-title">Data {table}</h2>
      <div class="scroll" tabindex="0" role="region" aria-label="Tabel {table}">
        <table><thead><tr>{headings}</tr></thead><tbody>{"".join(records)}</tbody></table>
      </div>
      <div class="pages"><p>{total} baris · Halaman {page} dari {last_page}</p>{previous}{following}</div>
    </section>"""


def render_schema(conn, table):
    columns = conn.execute('SELECT name,type,pk,"notnull" FROM pragma_table_info(?)', (table,))
    lines = []
    for name, kind, primary, required in columns:
        if name not in TABLES[table]:
            continue
        flags = "Primary key" if primary else ("Wajib" if required else "Opsional")
        lines.append(f"<tr><td>{escape(name)}</td><td>{escape(kind)}</td><td>{flags}</td></tr>")
    foreign = conn.execute('SELECT "from","table","to" FROM pragma_foreign_key_list(?)', (table,))
    links = [
        f'<p><code>{escape(field)}</code> → <a href="{escape(page_link(parent))}"><code>{escape(parent)}.{escape(key)}</code></a></p>'
        for field, parent, key in foreign if parent in TABLES
    ]
    return f"""<section class="card" aria-labelledby="schema-title">
      <h2 id="schema-title">Struktur {table}</h2>
      <div class="scroll" tabindex="0" role="region" aria-label="Struktur kolom">
        <table><thead><tr><th scope="col">Kolom</th><th scope="col">Tipe</th><th scope="col">Aturan</th></tr></thead>
        <tbody>{"".join(lines)}</tbody></table>
      </div>
      <div class="links">
        {"".join(links) if links else "<p>Tabel ini tidak punya foreign key keluar.</p>"}
      </div>
    </section>"""


def document(table, data, schema):
    nav = []
    for name in TABLES:
        current = ' aria-current="page"' if name == table else ""
        nav.append(f'<a href="{escape(page_link(name))}"{current}>{name}</a>')
    return f"""<!doctype html><html lang="id"><head>
      <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
      <title>Database SQLite · Kantin POS</title><style>{CSS}</style>
      </head><body><main class="wrap">
        <header><div><h1>Database Kantin POS</h1><p>database/kantin_pos.db</p></div>
        <span class="tag">Baca saja</span></header>
        <nav aria-label="Tabel SQLite">{"".join(nav)}</nav>
        {data}{schema}
      </main></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.serve(body=True)

    def do_HEAD(self):
        self.serve(body=False)

    def serve(self, *, body):
        request = urlsplit(self.path)
        if request.path != "/":
            self.send_error(404)
            return
        params = parse_qs(request.query)
        table = params.get("tabel", ["produk"])[0]
        if table not in TABLES:
            self.send_error(404, "Tabel tidak tersedia")
            return
        raw_page = params.get("halaman", ["1"])[0]
        page = max(1, int(raw_page)) if len(raw_page) <= 9 and raw_page.isdecimal() else 1
        try:
            with closing(sqlite3.connect(DATABASE.as_uri() + "?mode=ro", uri=True)) as conn:
                conn.execute("PRAGMA query_only = ON")
                content = document(table, render_table(conn, table, page), render_schema(conn, table))
        except sqlite3.Error:
            self.send_error(503, "Database Kantin POS belum bisa dibaca")
            return
        data = content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if body:
            self.wfile.write(data)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 5071), Handler) as server:
        print("Database Kantin POS · http://localhost:5071/", flush=True)
        server.serve_forever()
