# Kantin POS

**Aplikasi kasir dan persediaan kantin** · Python, Flask, Jinja, dan SQLite

Kasir mencatat pesanan dan mencetak struk. Pemilik bisa langsung melihat penjualan di dashboard dan memeriksa produk yang perlu diisi ulang.

<picture>
  <source media="(max-width: 600px)" srcset="docs/screens/kantin-phone.jpg">
  <img width="100%" src="docs/screens/kantin-showcase.jpg" alt="Katalog kasir, struk penjualan Rp40.000, dan ringkasan penjualan untuk pemilik.">
</picture>

Tangkapan layar diambil dari aplikasi yang berjalan lokal dengan **data simulasi**. Angka penjualan di bawah ini berasal dari 16 transaksi demo.

## Dari pesanan ke laporan

**1. Kasir memilih menu.** Dua porsi Nasi Ayam seharga Rp15.000 per porsi dan dua Es Teh seharga Rp5.000 per gelas masuk ke keranjang. Pada tahap ini stok belum berubah.

[Katalog desktop](docs/screens/kasir.png) · [Katalog HP](docs/screens/kasir-hp.png) · [Konfirmasi pesanan](docs/screens/konfirmasi.png)

**2. Kasir menyimpan penjualan.** Server memeriksa ulang harga dan ketersediaan produk. Struk `TR-0016` mencatat total **Rp40.000**. Stok Nasi Ayam berkurang dari 11 ke 9 porsi dan Es Teh dari 17 ke 15 gelas.

[Halaman bukti](docs/screens/struk.png) · [Struk lengkap](docs/screens/nota.png) · [Stok setelah transaksi](docs/screens/stok.png)

**3. Pemilik memeriksa hasil.** Dashboard memperlihatkan penjualan tujuh hari terakhir, produk terlaris, dan stok rendah. Dalam demo ini, Nasi Goreng tersisa 4 porsi dengan batas minimum 5. Laporan periode yang dipilih mencatat total penjualan Rp336.000.

[Dashboard pemilik](docs/screens/pemilik.png) · [Laporan penjualan](docs/screens/laporan.png)

## Menjalankan demo lokal

Gunakan Python 3.12 dan Git. Jalankan perintah berikut di PowerShell dari folder tempat proyek akan disimpan.

```powershell
git clone https://github.com/rizqullahsaptr/kantin-pos.git
cd kantin-pos
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Buat database demo

Di salinan baru, jalankan perintah berikut satu kali.

```powershell
.\.venv\Scripts\python.exe init_demo.py
```

Buat kata sandi minimal delapan karakter untuk masing-masing akun saat diminta. Akun **kasir** digunakan untuk penjualan. Akun **pemilik** digunakan untuk mengelola produk, menyesuaikan stok, dan membuka laporan.

Database baru berisi lima produk dan **belum memiliki transaksi**. Riwayat pada screenshot dibuat terpisah untuk demonstrasi. Skrip inisialisasi berhenti jika file tujuan sudah ada.

### Jalankan server

```powershell
.\.venv\Scripts\python.exe jalankan_uas.py
```

Buka [Kantin POS di komputer ini](http://127.0.0.1:5070/). Untuk menjalankan ulang, cukup mulai server dengan database yang sudah ada. Tekan `Ctrl+C` untuk berhenti.

<details>
<summary>Menjalankan demo terpisah jika database utama sudah ada</summary>

Pilih nama file baru di folder `database`. Di jendela PowerShell baru, jalankan dari folder proyek.

```powershell
$env:KANTIN_DB = "database/demo-baru.db"
.\.venv\Scripts\python.exe init_demo.py
.\.venv\Scripts\python.exe jalankan_uas.py --db $env:KANTIN_DB --port 5071
```

Buka [demo terpisah](http://127.0.0.1:5071/). Gunakan opsi `--db` yang sama saat memulai ulang server.

</details>

## Cara aplikasi menjaga konsistensi stok

- [Route transaksi](routes/transaksi_routes.py) menyimpan keranjang sementara di sesi. Saat konfirmasi, aplikasi memeriksa token sekali pakai untuk mencegah pengiriman ulang formulir yang sama.
- [Layanan transaksi](services/transaksi_service.py) menggabungkan produk yang sama, membaca ulang stok dan harga, lalu menghitung subtotal di server. Detail transaksi menyimpan nama dan harga saat penjualan agar struk lama tetap sesuai.
- [Lapisan database](db.py) memakai `BEGIN IMMEDIATE`. Penjualan, detail item, pengurangan stok, dan notifikasi disimpan bersama. Jika salah satu langkah gagal, SQLite membatalkan perubahan dalam transaksi itu.
- [Layanan laporan](services/laporan_service.py) mengolah data penjualan per periode. [Skema SQLite](database/schema.sql) mendefinisikan tabel produk, pengguna, transaksi, detail, dan notifikasi.

## Cek alur secara manual

1. Masuk sebagai kasir. Pilih satu Nasi Ayam dan satu Es Teh di database demo baru. Periksa total Rp20.000.
2. Buka konfirmasi tanpa menyimpan. Stok masih 20 porsi dan 25 gelas.
3. Simpan satu kali. Buka riwayat dan cocokkan struk dengan pesanan. Stok kini 19 porsi dan 24 gelas.
4. Masuk sebagai pemilik. Buka laporan hari ini dan cocokkan nilainya dengan struk. Cek juga peringatan untuk Nasi Goreng yang sejak awal berada di bawah batas minimum.

---

Dikembangkan oleh [Muhammad Rizqullah Saputra](https://github.com/rizqullahsaptr) untuk Praktikum Sistem Informasi.
