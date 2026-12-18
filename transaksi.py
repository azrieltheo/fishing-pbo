from datetime import datetime

from produk import bilangan_bulat, rupiah


class Transaksi:
    def __init__(self, database, pengguna):
        self.__db = database
        self.__pengguna = pengguna
        self.__keranjang = {}

    def ambil_keranjang(self):
        return list(self.__keranjang.values())

    def total(self):
        total = 0
        for item in self.ambil_keranjang():
            total += item[2] * item[3]
        return total

    def tambah_produk(self, nama, jumlah):
        produk = self.__db.cari_produk(nama)
        id_produk = produk.ambil_id()
        kebutuhan = [(id_produk, produk.ambil_nama(), 1)]
        self.__tambah(("produk", id_produk), nama, produk.ambil_harga(), jumlah, kebutuhan)

    def tambah_paket(self, id_paket, jumlah):
        paket = self.__db.ambil_paket(id_paket)
        komponen = self.__db.komponen_paket(id_paket)
        if paket is None or not komponen:
            raise ValueError("Paket tidak tersedia.")
        kebutuhan = []
        for produk in komponen:
            kebutuhan.append((produk["id"], produk["nama"], produk["jumlah"]))
        self.__tambah(("paket", id_paket), paket["nama"], paket["harga"], jumlah, kebutuhan)

    def __tambah(self, kunci, nama, harga, jumlah, komponen):
        jumlah = bilangan_bulat(jumlah, "Jumlah", 1, 1000000000)
        keranjang = self.__keranjang.copy()
        if kunci in keranjang:
            harga = keranjang[kunci][2]
            jumlah += keranjang[kunci][3]
        keranjang[kunci] = (kunci, nama, harga, jumlah, komponen)
        for nama_produk, diperlukan in self.__kebutuhan(keranjang).values():
            if self.__db.cari_produk(nama_produk).ambil_stok() < diperlukan:
                raise ValueError("Stok " + nama_produk + " tidak mencukupi.")
        self.__keranjang = keranjang

    def hapus(self, kunci):
        self.__keranjang.pop(kunci, None)

    def __kebutuhan(self, keranjang):
        hasil = {}
        for item in keranjang.values():
            for id_produk, nama, jumlah_komponen in item[4]:
                jumlah_lama = hasil.get(id_produk, (nama, 0))[1]
                hasil[id_produk] = (nama, jumlah_lama + jumlah_komponen * item[3])
        return hasil

    def bayar(self, uang):
        if not self.__keranjang:
            raise ValueError("Keranjang masih kosong.")
        uang = bilangan_bulat(uang, "Pembayaran", 1, 900000000000000)
        total = self.total()
        if uang < total:
            raise ValueError("Uang pembayaran kurang.")

        koneksi = self.__db.ambil_koneksi()
        kebutuhan = self.__kebutuhan(self.__keranjang)
        waktu = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        # Semua perubahan dibatalkan jika salah satu stok kurang.
        with koneksi:
            kursor = koneksi.execute(
                """INSERT INTO transaksi (pengguna_id, waktu, total, bayar, kembalian)
                   SELECT id, ?, ?, ?, ? FROM pengguna
                   WHERE id = ? AND aktif = 1 AND peran = 'Kasir'""",
                (waktu, total, uang, uang - total, self.__pengguna.ambil_id()),
            )
            if kursor.rowcount != 1:
                raise ValueError("Akun kasir tidak aktif.")
            nomor = kursor.lastrowid
            for id_produk, data in kebutuhan.items():
                nama, jumlah = data
                kursor = koneksi.execute(
                    "UPDATE produk SET stok = stok - ? WHERE id = ? AND stok >= ?",
                    (jumlah, id_produk, jumlah),
                )
                if kursor.rowcount != 1:
                    raise ValueError("Stok " + nama + " tidak mencukupi.")
            for item in self.ambil_keranjang():
                koneksi.execute(
                    """INSERT INTO detail_transaksi (transaksi_id, nama, jumlah, harga)
                       VALUES (?, ?, ?, ?)""",
                    (nomor, item[1], item[3], item[2]),
                )
        self.__keranjang.clear()
        berubah = []
        for nama, jumlah in kebutuhan.values():
            berubah.append(self.__db.cari_produk(nama))
        self.__db.pengamat_stok.beri_tahu(berubah)
        return nomor


def riwayat(database, pengguna, awal="", akhir=""):
    sql = """SELECT transaksi.*, pengguna.username FROM transaksi
             JOIN pengguna ON pengguna.id = transaksi.pengguna_id WHERE 1 = 1"""
    parameter = []
    if pengguna.peran() == "Kasir":
        sql += " AND pengguna_id = ?"
        parameter.append(pengguna.ambil_id())
    if awal:
        sql += " AND waktu >= ?"
        parameter.append(awal + " 00:00:00")
    if akhir:
        sql += " AND waktu <= ?"
        parameter.append(akhir + " 23:59:59")
    sql += " ORDER BY transaksi.id DESC"
    return database.ambil_koneksi().execute(sql, parameter).fetchall()


def buat_struk(database, pengguna, nomor):
    koneksi = database.ambil_koneksi()
    data = koneksi.execute(
        """SELECT transaksi.*, pengguna.username FROM transaksi
           JOIN pengguna ON pengguna.id = transaksi.pengguna_id WHERE transaksi.id = ?""", (nomor,)
    ).fetchone()
    if data is None or (pengguna.peran() == "Kasir" and data["pengguna_id"] != pengguna.ambil_id()):
        raise ValueError("Struk tidak ditemukan.")
    baris = [
        "FISHING EQUIPMENT STORE", f"Struk #{data['id']:06d}", data["waktu"],
        "Kasir: " + data["username"], "-" * 44,
    ]
    for item in koneksi.execute(
        "SELECT * FROM detail_transaksi WHERE transaksi_id = ? ORDER BY id", (nomor,)
    ):
        baris.append(item["nama"])
        baris.append(
            f"  {item['jumlah']} x {rupiah(item['harga'])}"
            f" = {rupiah(item['jumlah'] * item['harga'])}"
        )
    baris.extend([
        "-" * 44, "Total    : " + rupiah(data["total"]),
        "Tunai    : " + rupiah(data["bayar"]), "Kembalian: " + rupiah(data["kembalian"]),
    ])
    return "\n".join(baris)
