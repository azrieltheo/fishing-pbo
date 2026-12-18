from pengguna import Admin, Kasir


class PabrikPengguna:
    @staticmethod
    def buat(id_pengguna, username, peran):
        if peran == "Admin":
            return Admin(id_pengguna, username)
        else:
            if peran == "Kasir":
                return Kasir(id_pengguna, username)
            raise ValueError("Peran pengguna tidak dikenal.")


class PengamatStok:
    def __init__(self):
        self.__pengamat = []

    def daftar(self, fungsi):
        if fungsi not in self.__pengamat:
            self.__pengamat.append(fungsi)

    def hapus(self, fungsi):
        if fungsi in self.__pengamat:
            self.__pengamat.remove(fungsi)

    def beri_tahu(self, produk_berubah):
        produk_minimum = []
        for produk in produk_berubah:
            if produk.ambil_stok() <= produk.ambil_batas_stok():
                produk_minimum.append(produk)
        if produk_minimum:
            for fungsi in self.__pengamat[:]:
                fungsi(produk_minimum)
