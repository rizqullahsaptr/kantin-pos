# Kantin POS

Aplikasi kasir dan persediaan untuk simulasi operasional kantin. Dibuat oleh Muhammad Rizqullah Saputra sebagai proyek Praktikum Sistem Informasi.

- **Kasir** memilih produk, menyimpan penjualan, mencetak struk, dan membuka riwayat.
- **Pemilik** mengelola produk dan stok, memantau stok rendah, dan melihat laporan penjualan.
- **Database** mencatat transaksi, rincian, dan perubahan stok dalam satu operasi SQLite.

Stack: Python, Flask, Jinja, SQLite, HTML, CSS, dan JavaScript.

## Menjalankan demo lokal

Gunakan Python 3.12 atau yang kompatibel. Di PowerShell, dari folder repo:

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe init_demo.py
    .\.venv\Scripts\python.exe jalankan_uas.py

Saat inisialisasi, buat kata sandi untuk akun **kasir** dan **pemilik**. Buka [Kantin POS](http://127.0.0.1:5070/), lalu coba kedua peran.

Database demo berisi produk sintetis dan mulai tanpa transaksi. SQLite menyimpan data di database/kantin_pos.db. File database dibuat lokal. Skema tabel tersedia di database/schema.sql.
