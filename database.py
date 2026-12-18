import sqlite3
from pathlib import Path

from patterns import PabrikPengguna, PengamatStok
from pengguna import cocok_password, hash_password, validasi_username
from produk import Produk


LOKASI_DATABASE = Path(__file__).resolve().parent / "toko.sqlite3"

DATA_PRODUK = (
    ("Joran Pancing", "Peralatan utama", 125000, "Joran teleskopik 1,8 m dengan dudukan reel."),
    ("Reel Pancing", "Peralatan utama", 95000, "Reel spinning ukuran 2000 untuk senar monofilamen."),
    ("Senar Pancing", "Rangkaian", 25000, "Senar monofilamen diameter 0,25 mm, panjang 100 m."),
    ("Kail Pancing", "Rangkaian", 12000, "Kail baja ukuran 8, satu bungkus berisi 10 buah."),
    ("Pelampung", "Rangkaian", 8000, "Pelampung busa dengan indikator warna terang."),
    ("Umpan Buatan", "Umpan", 35000, "Umpan minnow 5 cm untuk teknik casting."),
    ("Umpan Alami", "Umpan", 15000, "Satu kemasan cacing untuk memancing air tawar."),
    ("Kotak Pancing", "Penyimpanan", 65000, "Kotak plastik dengan sekat penyimpanan kail dan perlengkapan kecil."),
    ("Timah Pemberat", "Rangkaian", 10000, "Pemberat 10 gram, satu bungkus berisi 5 buah."),
    ("Jaring Ikan", "Aksesori", 45000, "Jaring serok diameter 30 cm dengan pegangan pendek."),
)

DATA_PAKET = (
    ("Paket Pemula", 250000, (1, 2, 3, 4, 5, 7)),
    ("Paket Casting", 275000, (1, 2, 3, 6)),
    ("Paket Dasaran", 260000, (1, 2, 3, 4, 7, 9)),
)


class Database:
    __instance = None

    @classmethod
    def ambil_instance(cls, lokasi=LOKASI_DATABASE):
        if cls.__instance is None:
            cls(lokasi)
        return cls.__instance

    def __init__(self, lokasi):
        if Database.__instance is not None:
            raise RuntimeError("Gunakan Database.ambil_instance() untuk koneksi yang sama.")
        self.__koneksi = sqlite3.connect(lokasi)
        self.__koneksi.row_factory = sqlite3.Row
        self.__koneksi.execute("PRAGMA foreign_keys = ON")
        self.pengamat_stok = PengamatStok()
        try:
            self.__siapkan_tabel()
        except Exception:
            self.__koneksi.close()
            raise
        Database.__instance = self

    def ambil_koneksi(self):
        return self.__koneksi

    def __siapkan_tabel(self):
        koneksi = self.__koneksi
        koneksi.executescript("""
            CREATE TABLE IF NOT EXISTS pengguna (
                id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL, peran TEXT NOT NULL CHECK(peran IN ('Admin', 'Kasir')),
                aktif INTEGER NOT NULL DEFAULT 1 CHECK(aktif IN (0, 1))
            );
            CREATE TABLE IF NOT EXISTS produk (
                id INTEGER PRIMARY KEY, nama TEXT NOT NULL UNIQUE, kategori TEXT NOT NULL,
                harga INTEGER NOT NULL CHECK(harga > 0), stok INTEGER NOT NULL CHECK(stok >= 0),
                batas_stok INTEGER NOT NULL CHECK(batas_stok >= 0), spesifikasi TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS paket (
                id INTEGER PRIMARY KEY, nama TEXT NOT NULL UNIQUE,
                harga INTEGER NOT NULL CHECK(harga > 0)
            );
            CREATE TABLE IF NOT EXISTS komponen_paket (
                paket_id INTEGER REFERENCES paket(id), produk_id INTEGER REFERENCES produk(id),
                jumlah INTEGER NOT NULL CHECK(jumlah > 0), PRIMARY KEY(paket_id, produk_id)
            );
            CREATE TABLE IF NOT EXISTS transaksi (
                id INTEGER PRIMARY KEY, pengguna_id INTEGER NOT NULL REFERENCES pengguna(id),
                waktu TEXT NOT NULL, total INTEGER NOT NULL CHECK(total > 0),
                bayar INTEGER NOT NULL CHECK(bayar >= total),
                kembalian INTEGER NOT NULL CHECK(kembalian = bayar - total)
            );
            CREATE TABLE IF NOT EXISTS detail_transaksi (
                id INTEGER PRIMARY KEY, transaksi_id INTEGER NOT NULL REFERENCES transaksi(id),
                nama TEXT NOT NULL, jumlah INTEGER NOT NULL CHECK(jumlah > 0),
                harga INTEGER NOT NULL CHECK(harga > 0)
            );
        """)
        with koneksi:
            if koneksi.execute("SELECT COUNT(*) FROM pengguna").fetchone()[0] == 0:
                koneksi.executemany(
                    "INSERT OR IGNORE INTO pengguna (username, password, peran) VALUES (?, ?, ?)",
                    (("admin", hash_password("Admin123!"), "Admin"),
                     ("kasir", hash_password("Kasir123!"), "Kasir")),
                )
            for nomor, data in enumerate(DATA_PRODUK, 1):
                nama, kategori, harga, spesifikasi = data
                koneksi.execute(
                    "INSERT OR IGNORE INTO produk VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (nomor, nama, kategori, harga, 20, 5, spesifikasi),
                )
            for nomor, data in enumerate(DATA_PAKET, 1):
                nama, harga, komponen = data
                koneksi.execute("INSERT OR IGNORE INTO paket VALUES (?, ?, ?)", (nomor, nama, harga))
                for id_produk in komponen:
                    koneksi.execute(
                        "INSERT OR IGNORE INTO komponen_paket VALUES (?, ?, 1)", (nomor, id_produk)
                    )

    def masuk(self, username, password):
        data = self.__koneksi.execute(
            "SELECT * FROM pengguna WHERE username = ? AND aktif = 1", (username.strip().lower(),)
        ).fetchone()
        if data is None or not cocok_password(password, data["password"]):
            raise ValueError("Username atau password salah.")
        return PabrikPengguna.buat(data["id"], data["username"], data["peran"])

    def daftar_kasir(self):
        return self.__koneksi.execute(
            "SELECT id, username, aktif FROM pengguna WHERE peran = ? ORDER BY username", ("Kasir",)
        ).fetchall()

    def tambah_kasir(self, username, password):
        username = validasi_username(username)
        sandi = hash_password(password)
        try:
            with self.__koneksi:
                self.__koneksi.execute(
                    "INSERT INTO pengguna (username, password, peran) VALUES (?, ?, ?)",
                    (username, sandi, "Kasir"),
                )
        except sqlite3.IntegrityError:
            raise ValueError("Username sudah digunakan.") from None

    def atur_aktif_kasir(self, id_kasir, aktif):
        with self.__koneksi:
            self.__koneksi.execute(
                "UPDATE pengguna SET aktif = ? WHERE id = ? AND peran = ?",
                (int(aktif), id_kasir, "Kasir"),
            )

    def reset_password_kasir(self, id_kasir, password):
        with self.__koneksi:
            self.__koneksi.execute(
                "UPDATE pengguna SET password = ? WHERE id = ? AND peran = ?",
                (hash_password(password), id_kasir, "Kasir"),
            )

    def ganti_password(self, pengguna, lama, baru):
        self.masuk(pengguna.ambil_username(), lama)
        with self.__koneksi:
            self.__koneksi.execute(
                "UPDATE pengguna SET password = ? WHERE id = ?",
                (hash_password(baru), pengguna.ambil_id()),
            )

    def daftar_produk(self):
        hasil = []
        for data in self.__koneksi.execute("SELECT * FROM produk ORDER BY id"):
            hasil.append(Produk(*data))
        return hasil

    def cari_produk(self, nama):
        data = self.__koneksi.execute("SELECT * FROM produk WHERE nama = ?", (nama,)).fetchone()
        if data is None:
            raise ValueError("Produk tidak ditemukan di database.")
        return Produk(*data)

    def simpan_produk(self, produk):
        with self.__koneksi:
            self.__koneksi.execute(
                """UPDATE produk SET kategori = ?, harga = ?, stok = ?, batas_stok = ?,
                   spesifikasi = ? WHERE id = ?""",
                (produk.ambil_kategori(), produk.ambil_harga(), produk.ambil_stok(),
                 produk.ambil_batas_stok(), produk.ambil_spesifikasi(), produk.ambil_id()),
            )
        self.pengamat_stok.beri_tahu([produk])

    def daftar_paket(self):
        return self.__koneksi.execute("SELECT * FROM paket ORDER BY id").fetchall()

    def ambil_paket(self, id_paket):
        return self.__koneksi.execute("SELECT * FROM paket WHERE id = ?", (id_paket,)).fetchone()

    def komponen_paket(self, id_paket):
        return self.__koneksi.execute(
            """SELECT produk.id, nama, stok, jumlah FROM komponen_paket
               JOIN produk ON produk.id = produk_id WHERE paket_id = ? ORDER BY produk.id""",
            (id_paket,),
        ).fetchall()

    def stok_minimum(self):
        hasil = []
        for produk in self.daftar_produk():
            if produk.ambil_stok() <= produk.ambil_batas_stok():
                hasil.append(produk)
        return hasil
