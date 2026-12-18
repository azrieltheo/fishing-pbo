import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, simpledialog, ttk

from produk import Produk, rupiah
from transaksi import buat_struk, riwayat


TEKNIK = (
    ("Pelampung", "Kolam / pemula", "Pasang pelampung di atas kail dan sesuaikan dengan kedalaman air."),
    ("Casting", "Sungai / ikan predator", "Lempar umpan buatan lalu gulung senar dengan jeda."),
    ("Dasaran", "Dasar air / ikan dasar", "Gunakan pemberat agar umpan alami berada dekat dasar."),
)


def buat_tabel(induk, kolom, lebar):
    bingkai = ttk.Frame(induk)
    bingkai.pack(fill="both", expand=True, pady=(6, 8))
    tabel = ttk.Treeview(bingkai, columns=kolom, show="headings", selectmode="browse", height=9)
    for nama, ukuran in zip(kolom, lebar):
        tabel.heading(nama, text=nama)
        tabel.column(nama, width=ukuran, minwidth=55)
    gulir = ttk.Scrollbar(bingkai, orient="vertical", command=tabel.yview)
    tabel.configure(yscrollcommand=gulir.set)
    gulir.pack(side="right", fill="y")
    tabel.pack(fill="both", expand=True)
    return tabel


def pilihan_tabel(tabel, pesan):
    pilihan = tabel.selection()
    if not pilihan:
        messagebox.showwarning("Pilih baris", pesan, parent=tabel)
        return None
    return pilihan[0]


def tampilkan_struk(induk, db, pengguna, nomor):
    isi = buat_struk(db, pengguna, nomor)
    jendela = tk.Toplevel(induk)
    jendela.title("Struk transaksi")
    jendela.transient(induk.winfo_toplevel())
    panel = ttk.Frame(jendela, padding=16)
    panel.pack(fill="both", expand=True)
    teks = tk.Text(panel, width=50, height=19, wrap="word", font="TkFixedFont")
    teks.insert("1.0", isi)
    teks.configure(state="disabled")
    teks.pack(fill="both", expand=True)

    def simpan():
        lokasi = filedialog.asksaveasfilename(
            parent=jendela, defaultextension=".txt", filetypes=[("Struk teks", "*.txt")],
            initialfile=f"struk-{nomor:06d}.txt",
        )
        if lokasi:
            try:
                with open(lokasi, "w", encoding="utf-8") as file:
                    file.write(isi + "\n")
            except OSError as galat:
                messagebox.showerror("Gagal menyimpan struk", str(galat), parent=jendela)

    ttk.Button(panel, text="Simpan struk", command=simpan).pack(side="left", pady=(10, 0))
    ttk.Button(panel, text="Tutup", command=jendela.destroy).pack(side="right", pady=(10, 0))
    jendela.grab_set()


def buat_tab_panduan(tab, db):
    ttk.Label(tab, text="Teknik memancing", style="Bagian.TLabel").pack(anchor="w")
    for nama, situasi, petunjuk in TEKNIK:
        ttk.Label(tab, text=f"{nama} · {situasi}", style="Bagian.TLabel").pack(anchor="w", pady=(8, 0))
        ttk.Label(tab, text=petunjuk, wraplength=720).pack(anchor="w")
    ttk.Separator(tab).pack(fill="x", pady=15)
    ttk.Label(tab, text="Rekomendasi perlengkapan", style="Bagian.TLabel").pack(anchor="w")
    lokasi = ttk.Combobox(tab, state="readonly", width=33)
    lokasi["values"] = [data[1] for data in TEKNIK]
    lokasi.current(0)
    lokasi.pack(anchor="w", pady=6)
    hasil = ttk.Label(tab, wraplength=720, justify="left")
    hasil.pack(anchor="w", pady=4)

    def rekomendasi(event=None):
        situasi = lokasi.get()
        # Aturan sederhana menghubungkan kondisi memancing dengan paket.
        if situasi == "Kolam / pemula":
            nama_paket = "Paket Pemula"
        elif situasi == "Sungai / ikan predator":
            nama_paket = "Paket Casting"
        else:
            nama_paket = "Paket Dasaran"
        for paket in db.daftar_paket():
            if paket["nama"] == nama_paket:
                nama_produk = []
                for produk in db.komponen_paket(paket["id"]):
                    nama_produk.append(produk["nama"] + " × " + str(produk["jumlah"]))
                hasil.configure(text=f"{nama_paket} · {rupiah(paket['harga'])}\n" + ", ".join(nama_produk))
                break

    lokasi.bind("<<ComboboxSelected>>", rekomendasi)
    rekomendasi()


class TampilanRiwayat:
    def __init__(self, tab, db, pengguna):
        self.tab = tab
        self.db = db
        self.pengguna = pengguna
        self.periode = ("", "")
        filter_tanggal = ttk.Frame(tab)
        filter_tanggal.pack(fill="x")
        ttk.Label(filter_tanggal, text="Tanggal awal (YYYY-MM-DD)").grid(row=0, column=0, sticky="w")
        ttk.Label(filter_tanggal, text="Tanggal akhir (YYYY-MM-DD)").grid(row=0, column=1, sticky="w")
        self.awal = ttk.Entry(filter_tanggal, width=24)
        self.akhir = ttk.Entry(filter_tanggal, width=24)
        self.awal.grid(row=1, column=0, sticky="w", padx=(0, 12))
        self.akhir.grid(row=1, column=1, sticky="w", padx=(0, 12))
        ttk.Button(filter_tanggal, text="Terapkan filter", command=self.muat).grid(row=1, column=2)
        self.tabel = buat_tabel(tab, ("Nomor", "Waktu", "Kasir", "Total", "Tunai", "Kembalian"),
                                (78, 156, 112, 118, 118, 118))
        bawah = ttk.Frame(tab)
        bawah.pack(fill="x")
        self.ringkasan = ttk.Label(bawah, style="Bagian.TLabel")
        self.ringkasan.pack(side="left")
        ttk.Button(bawah, text="Lihat struk", command=self.struk).pack(side="right")
        self.muat()

    def tanggal(self, kolom):
        nilai = kolom.get().strip()
        if not nilai:
            return ""
        return datetime.strptime(nilai, "%Y-%m-%d").date().isoformat()

    def muat(self):
        try:
            awal, akhir = self.tanggal(self.awal), self.tanggal(self.akhir)
        except ValueError:
            messagebox.showwarning("Tanggal tidak valid", "Gunakan format YYYY-MM-DD.", parent=self.tab)
            return
        if awal and akhir and awal > akhir:
            messagebox.showwarning("Tanggal tidak valid", "Tanggal akhir mendahului tanggal awal.",
                                   parent=self.tab)
            return
        self.periode = (awal, akhir)
        self.segarkan()

    def segarkan(self):
        data = riwayat(self.db, self.pengguna, *self.periode)
        self.tabel.delete(*self.tabel.get_children())
        omzet = 0
        for baris in data:
            omzet += baris["total"]
            self.tabel.insert("", "end", iid=str(baris["id"]), values=(
                f"#{baris['id']:06d}", baris["waktu"], baris["username"], rupiah(baris["total"]),
                rupiah(baris["bayar"]), rupiah(baris["kembalian"]),
            ))
        self.ringkasan.configure(text=f"{len(data)} transaksi  ·  Penjualan {rupiah(omzet)}")

    def struk(self):
        nomor = pilihan_tabel(self.tabel, "Pilih transaksi untuk melihat struk.")
        if nomor is not None:
            tampilkan_struk(self.tab, self.db, self.pengguna, int(nomor))


class HalamanAdmin:
    def __init__(self, notebook, db, pengguna, segarkan_dashboard):
        self.db = db
        self.segarkan_dashboard = segarkan_dashboard
        self.tab_produk = ttk.Frame(notebook, padding=14)
        notebook.add(self.tab_produk, text="Produk")
        self.tabel = buat_tabel(self.tab_produk, ("Produk", "Kategori", "Harga", "Stok", "Batas"),
                               (210, 145, 110, 70, 70))
        self.tabel.bind("<<TreeviewSelect>>", self.pilih_produk)
        formulir = ttk.Frame(self.tab_produk)
        formulir.pack(fill="x")
        self.formulir = []
        nama_kolom = ("Kategori", "Harga (Rp)", "Stok", "Batas stok", "Spesifikasi")
        for nomor, nama in enumerate(nama_kolom):
            self.formulir.append(self.kolom(formulir, nama, nomor))
        ttk.Button(formulir, text="Simpan produk", command=self.simpan_produk).grid(
            row=5, column=1, sticky="w", pady=5
        )
        self.muat_produk()

        self.tab_kasir = ttk.Frame(notebook, padding=14)
        notebook.add(self.tab_kasir, text="Akun kasir")
        self.akun = buat_tabel(self.tab_kasir, ("Username", "Status"), (230, 150))
        tambah = ttk.Frame(self.tab_kasir)
        tambah.pack(fill="x")
        self.username = self.kolom(tambah, "Username baru", 0)
        self.password = self.kolom(tambah, "Password baru", 1, "*")
        ttk.Button(tambah, text="Tambah kasir", command=self.tambah_kasir).grid(row=2, column=1, sticky="w")
        aksi = ttk.Frame(self.tab_kasir)
        aksi.pack(fill="x", pady=(12, 0))
        ttk.Button(aksi, text="Reset password", command=self.reset_password).pack(side="left")
        ttk.Button(aksi, text="Aktifkan / nonaktifkan", command=self.ubah_status).pack(side="left", padx=8)
        self.muat_kasir()

        panduan = ttk.Frame(notebook, padding=14)
        notebook.add(panduan, text="Teknik & rekomendasi")
        buat_tab_panduan(panduan, db)
        laporan = ttk.Frame(notebook, padding=14)
        notebook.add(laporan, text="Riwayat & laporan")
        self.riwayat = TampilanRiwayat(laporan, db, pengguna)

    def kolom(self, induk, nama, baris, tampil=""):
        ttk.Label(induk, text=nama).grid(row=baris, column=0, sticky="w", padx=(0, 12), pady=2)
        kolom = ttk.Entry(induk, show=tampil)
        kolom.grid(row=baris, column=1, sticky="ew", pady=2)
        induk.columnconfigure(1, weight=1)
        return kolom

    def muat_produk(self):
        self.tabel.delete(*self.tabel.get_children())
        self.produk = {}
        for barang in self.db.daftar_produk():
            kunci = str(barang.ambil_id())
            self.produk[kunci] = barang
            self.tabel.insert("", "end", iid=kunci, values=(
                barang.ambil_nama(), barang.ambil_kategori(), rupiah(barang.ambil_harga()),
                barang.ambil_stok(), barang.ambil_batas_stok(),
            ))
        for kolom in self.formulir:
            kolom.delete(0, "end")

    def pilih_produk(self, event=None):
        pilihan = self.tabel.selection()
        if pilihan:
            barang = self.produk[pilihan[0]]
            nilai = (barang.ambil_kategori(), barang.ambil_harga(), barang.ambil_stok(),
                     barang.ambil_batas_stok(), barang.ambil_spesifikasi())
            for kolom, isi in zip(self.formulir, nilai):
                kolom.delete(0, "end")
                kolom.insert(0, isi)

    def simpan_produk(self):
        pilihan = pilihan_tabel(self.tabel, "Pilih produk yang ingin diubah.")
        if pilihan is None:
            return
        nilai = []
        for kolom in self.formulir:
            nilai.append(kolom.get())
        try:
            barang = Produk(int(pilihan), self.produk[pilihan].ambil_nama(), *nilai)
            self.db.simpan_produk(barang)
        except ValueError as galat:
            messagebox.showwarning("Produk belum disimpan", str(galat), parent=self.tab_produk)
            return
        self.muat_produk()
        self.tabel.selection_set(pilihan)
        self.segarkan_dashboard()

    def muat_kasir(self):
        self.akun.delete(*self.akun.get_children())
        self.kasir = {}
        for baris in self.db.daftar_kasir():
            kunci = str(baris["id"])
            self.kasir[kunci] = baris
            status = "Aktif" if baris["aktif"] else "Nonaktif"
            self.akun.insert("", "end", iid=kunci, values=(baris["username"], status))

    def tambah_kasir(self):
        try:
            self.db.tambah_kasir(self.username.get(), self.password.get())
        except ValueError as galat:
            messagebox.showwarning("Akun belum dibuat", str(galat), parent=self.tab_kasir)
            return
        self.username.delete(0, "end")
        self.password.delete(0, "end")
        self.muat_kasir()

    def reset_password(self):
        pilihan = pilihan_tabel(self.akun, "Pilih akun kasir.")
        if pilihan is None:
            return
        password = simpledialog.askstring("Reset password", "Password baru (minimal 8 karakter)",
                                          show="*", parent=self.tab_kasir)
        if password is not None:
            try:
                self.db.reset_password_kasir(int(pilihan), password)
            except ValueError as galat:
                messagebox.showwarning("Password belum diubah", str(galat), parent=self.tab_kasir)
                return
            messagebox.showinfo("Password diperbarui", "Password kasir berhasil diubah.",
                                parent=self.tab_kasir)

    def ubah_status(self):
        pilihan = pilihan_tabel(self.akun, "Pilih akun kasir.")
        if pilihan is not None:
            self.db.atur_aktif_kasir(int(pilihan), not self.kasir[pilihan]["aktif"])
            self.muat_kasir()
