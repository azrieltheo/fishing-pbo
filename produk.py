def bilangan_bulat(nilai, nama, minimum=0, maksimum=1000000000):
    teks = str(nilai).strip()
    if not teks.isascii() or not teks.isdecimal() or len(teks) > 15:
        raise ValueError(nama + " harus berupa bilangan bulat.")
    angka = int(teks)
    if angka < minimum or angka > maksimum:
        raise ValueError(f"{nama} harus antara {minimum} dan {maksimum}.")
    return angka


def rupiah(nilai):
    return "Rp" + format(nilai, ",").replace(",", ".")


class Produk:
    def __init__(self, id_produk, nama, kategori, harga, stok, batas_stok, spesifikasi):
        self.__id = id_produk
        self.__nama = nama
        self.atur_kategori(kategori)
        self.atur_harga(harga)
        self.atur_stok(stok)
        self.atur_batas_stok(batas_stok)
        self.atur_spesifikasi(spesifikasi)

    def ambil_id(self):
        return self.__id

    def ambil_nama(self):
        return self.__nama

    def ambil_kategori(self):
        return self.__kategori

    def atur_kategori(self, kategori):
        kategori = kategori.strip()
        if not kategori or len(kategori) > 60:
            raise ValueError("Kategori harus berisi 1 sampai 60 karakter.")
        self.__kategori = kategori

    def ambil_harga(self):
        return self.__harga

    def atur_harga(self, harga):
        self.__harga = bilangan_bulat(harga, "Harga", 1)

    def ambil_stok(self):
        return self.__stok

    def atur_stok(self, stok):
        self.__stok = bilangan_bulat(stok, "Stok")

    def ambil_batas_stok(self):
        return self.__batas_stok

    def atur_batas_stok(self, batas):
        self.__batas_stok = bilangan_bulat(batas, "Batas stok")

    def ambil_spesifikasi(self):
        return self.__spesifikasi

    def atur_spesifikasi(self, spesifikasi):
        spesifikasi = spesifikasi.strip()
        if not spesifikasi or len(spesifikasi) > 500:
            raise ValueError("Spesifikasi harus berisi 1 sampai 500 karakter.")
        self.__spesifikasi = spesifikasi
