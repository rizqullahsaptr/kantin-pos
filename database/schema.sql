-- =====================================================================
-- Skema database Kantin POS — rekonstruksi dari rancangan Modul 5
-- (LAPRAK_SISTEM_INFORMASI_MODUL_5_240605110102.pdf, Aktivitas 7-8).
--
-- File database asli Modul 5 (.sqlite/.db) TIDAK ditemukan di laptop ini,
-- sehingga skema ini direkonstruksi dari rancangan tertulis pada laporan
-- Modul 5: 5 tabel, PK/FK, tipe data, dan constraint yang sama.
-- =====================================================================

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------
-- Tabel: pengguna  (E-01)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pengguna (
    id_pengguna INTEGER PRIMARY KEY AUTOINCREMENT,
    nama        VARCHAR(50)  NOT NULL,
    username    VARCHAR(30)  NOT NULL UNIQUE,
    password    VARCHAR(100) NOT NULL,
    role        VARCHAR(10)  NOT NULL CHECK (role IN ('kasir','pemilik'))
);

-- ---------------------------------------------------------------------
-- Tabel: produk  (E-02)
-- Catatan teknis: kolom `harga` pada rancangan Modul 5 bertipe
-- DECIMAL(10,2). SQLite tidak punya tipe DECIMAL asli, dan menyimpan uang
-- sebagai float berisiko error pembulatan. Karena itu harga disimpan
-- sebagai INTEGER dalam satuan rupiah (tanpa sen). Perubahan kecil ini
-- dicatat pada laporan Modul 7 Aktivitas 3.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS produk (
    id_produk    INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_produk  VARCHAR(50) NOT NULL,
    kategori     VARCHAR(30),
    harga        INTEGER     NOT NULL CHECK (harga >= 0),
    stok         INTEGER     NOT NULL CHECK (stok >= 0),
    stok_minimum INTEGER     NOT NULL CHECK (stok_minimum >= 0),
    status       VARCHAR(10) NOT NULL DEFAULT 'aktif'
                 CHECK (status IN ('aktif','nonaktif'))
);

-- ---------------------------------------------------------------------
-- Tabel: transaksi  (E-03)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS transaksi (
    id_transaksi INTEGER PRIMARY KEY AUTOINCREMENT,
    id_pengguna  INTEGER  NOT NULL,
    tanggal      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    total        INTEGER  NOT NULL DEFAULT 0,
    status       VARCHAR(15) NOT NULL DEFAULT 'disimpan'
                 CHECK (status IN ('disimpan','dibatalkan')),
    FOREIGN KEY (id_pengguna) REFERENCES pengguna(id_pengguna)
);

-- ---------------------------------------------------------------------
-- Tabel: detail_transaksi  (E-04)  — menyelesaikan relasi M:N
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS detail_transaksi (
    id_detail    INTEGER PRIMARY KEY AUTOINCREMENT,
    id_transaksi INTEGER NOT NULL,
    id_produk    INTEGER NOT NULL,
    jumlah       INTEGER NOT NULL CHECK (jumlah > 0),
    subtotal     INTEGER NOT NULL CHECK (subtotal >= 0),
    -- Ditambahkan pada Modul 8 (lihat database/migrasi_modul8.sql):
    -- nama dan harga satuan saat transaksi terjadi, supaya laporan lama
    -- tidak berubah ketika master produk diubah. Baris lama diisi lewat
    -- backfill migrasi; nilainya boleh NULL.
    nama_produk_snapshot VARCHAR(50),
    harga_satuan         INTEGER,
    FOREIGN KEY (id_transaksi) REFERENCES transaksi(id_transaksi),
    FOREIGN KEY (id_produk)    REFERENCES produk(id_produk)
);

-- ---------------------------------------------------------------------
-- Tabel: notifikasi_stok  (E-05)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifikasi_stok (
    id_notifikasi INTEGER PRIMARY KEY AUTOINCREMENT,
    id_produk     INTEGER NOT NULL,
    tanggal       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    pesan         VARCHAR(150) NOT NULL,
    status_baca   VARCHAR(10)  NOT NULL DEFAULT 'belum'
                  CHECK (status_baca IN ('belum','sudah')),
    FOREIGN KEY (id_produk) REFERENCES produk(id_produk)
);

CREATE INDEX IF NOT EXISTS idx_detail_transaksi ON detail_transaksi(id_transaksi);
CREATE INDEX IF NOT EXISTS idx_detail_produk    ON detail_transaksi(id_produk);
CREATE INDEX IF NOT EXISTS idx_transaksi_tanggal ON transaksi(tanggal);
CREATE INDEX IF NOT EXISTS idx_notif_produk     ON notifikasi_stok(id_produk);

-- Ditambahkan pada Modul 8: filter rentang tanggal pada Riwayat Transaksi
-- dan Laporan Penjualan menyaring status + tanggal sekaligus.
CREATE INDEX IF NOT EXISTS idx_transaksi_status_tanggal ON transaksi(status, tanggal);
CREATE INDEX IF NOT EXISTS idx_notif_tanggal ON notifikasi_stok(tanggal);
