from queue import Empty, Queue
from threading import Thread
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageOps, ImageTk

from admin import TampilanRiwayat, buat_tab_panduan, buat_tabel, pilihan_tabel, tampilkan_struk
from produk import rupiah
from scanner import Scanner
from transaksi import Transaksi


class HalamanKasir:
    def __init__(self, notebook, db, pengguna):
        self.db = db
        self.pengguna = pengguna
        self.transaksi = Transaksi(db, pengguna)
        self.scanner = Scanner()
        self.antrian = Queue()
        self.jadwal = None
        self.produk_terdeteksi = ""
        self.foto = None
        self.tab_jual = ttk.Frame(notebook, padding=14)
        notebook.add(self.tab_jual, text="Penjualan")
        self.buat_penjualan()

        self.tab_katalog = ttk.Frame(notebook, padding=14)
        notebook.add(self.tab_katalog, text="Katalog & paket")
        self.katalog = buat_tabel(self.tab_katalog, ("Produk", "Kategori", "Harga", "Stok"),
                                 (200, 130, 108, 74))
        self.katalog.bind("<<TreeviewSelect>>", self.lihat_spesifikasi)
        self.spesifikasi = ttk.Label(self.tab_katalog, wraplength=720)
        self.spesifikasi.pack(anchor="w", pady=(0, 12))
        ttk.Label(self.tab_katalog, text="Isi dan stok paket", style="Bagian.TLabel").pack(anchor="w")
        self.info_paket = ttk.Label(self.tab_katalog, wraplength=720, justify="left")
        self.info_paket.pack(anchor="w", pady=6)

        panduan = ttk.Frame(notebook, padding=14)
        notebook.add(panduan, text="Teknik & rekomendasi")
        buat_tab_panduan(panduan, db)
        laporan = ttk.Frame(notebook, padding=14)
        notebook.add(laporan, text="Riwayat penjualan")
        self.riwayat = TampilanRiwayat(laporan, db, pengguna)
        self.muat_persediaan()

    def buat_penjualan(self):
        sumber = ttk.Frame(self.tab_jual)
        sumber.pack(fill="x")
        sumber.columnconfigure(0, weight=3)
        sumber.columnconfigure(1, weight=2)
        deteksi = ttk.LabelFrame(sumber, text="Deteksi produk", padding=10)
        deteksi.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.tombol_foto = ttk.Button(deteksi, text="Unggah foto", command=self.pilih_foto)
        self.tombol_foto.grid(row=0, column=0, sticky="w")
        self.pratinjau = ttk.Label(deteksi)
        self.pratinjau.grid(row=1, column=0, sticky="w", pady=4)
        self.hasil = ttk.Label(deteksi, text="Pilih foto untuk mendeteksi produk.", wraplength=238,
                              justify="left")
        self.hasil.grid(row=1, column=1, sticky="w", padx=8, pady=4)
        self.jumlah_produk = self.kolom_jumlah(deteksi, 2)
        self.tombol_produk = ttk.Button(deteksi, text="Tambah produk", command=self.tambah_produk,
                                        state="disabled")
        self.tombol_produk.grid(row=2, column=1, sticky="w", padx=8)

        paket = ttk.LabelFrame(sumber, text="Paket perlengkapan", padding=10)
        paket.grid(row=0, column=1, sticky="nsew")
        self.pilihan_paket = ttk.Combobox(paket, state="readonly", width=27)
        self.pilihan_paket.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.pilihan_paket.bind("<<ComboboxSelected>>", self.lihat_paket)
        self.detail_paket = ttk.Label(paket, wraplength=245, justify="left")
        self.detail_paket.grid(row=1, column=0, columnspan=2, sticky="w", pady=6)
        self.jumlah_paket = self.kolom_jumlah(paket, 2)
        ttk.Button(paket, text="Tambah paket", command=self.tambah_paket).grid(
            row=2, column=1, sticky="w", padx=8
        )

        ttk.Label(self.tab_jual, text="Keranjang", style="Bagian.TLabel").pack(anchor="w", pady=(10, 0))
        self.keranjang = buat_tabel(self.tab_jual, ("Barang", "Jumlah", "Harga", "Subtotal"),
                                   (260, 75, 120, 130))
        self.keranjang.configure(height=7)
        bawah = ttk.Frame(self.tab_jual)
        bawah.pack(fill="x")
        ttk.Button(bawah, text="Hapus pilihan", command=self.hapus).pack(side="left")
        self.total = ttk.Label(bawah, text="Total Rp0", style="Bagian.TLabel")
        self.total.pack(side="right")
        pembayaran = ttk.Frame(self.tab_jual)
        pembayaran.pack(fill="x", pady=(9, 0))
        ttk.Label(pembayaran, text="Uang tunai (Rp)").pack(side="left")
        self.uang = ttk.Entry(pembayaran, width=20)
        self.uang.pack(side="left", padx=8)
        ttk.Button(pembayaran, text="Bayar & buka struk", command=self.bayar).pack(side="left")
        self.kembalian = ttk.Label(pembayaran)
        self.kembalian.pack(side="right")

    def kolom_jumlah(self, induk, baris):
        panel = ttk.Frame(induk)
        panel.grid(row=baris, column=0, sticky="w")
        ttk.Label(panel, text="Jumlah").pack(side="left")
        jumlah = ttk.Entry(panel, width=5)
        jumlah.insert(0, "1")
        jumlah.pack(side="left", padx=(6, 0))
        return jumlah

    def pilih_foto(self):
        lokasi = filedialog.askopenfilename(
            parent=self.tab_jual,
            filetypes=[("Foto", "*.jpg *.jpeg *.png *.bmp *.webp"), ("Semua berkas", "*.*")],
        )
        if not lokasi:
            return
        # Hasil lama dibersihkan sebelum gambar baru diperiksa.
        self.produk_terdeteksi = ""
        self.tombol_produk.configure(state="disabled")
        self.pratinjau.configure(image="")
        self.foto = None
        try:
            with Image.open(lokasi) as foto:
                kecil = ImageOps.exif_transpose(foto).convert("RGB")
                kecil.thumbnail((96, 84))
                self.foto = ImageTk.PhotoImage(kecil, master=self.tab_jual)
        except (OSError, ValueError, Image.DecompressionBombError) as galat:
            self.hasil.configure(text="Foto tidak dapat dibuka.")
            messagebox.showwarning("Foto tidak valid", str(galat), parent=self.tab_jual)
            return
        self.pratinjau.configure(image=self.foto)
        self.hasil.configure(text="Memeriksa foto…")
        self.tombol_foto.configure(state="disabled")
        # TensorFlow berjalan di thread terpisah agar jendela tetap merespons.
        Thread(target=self.deteksi_foto, args=(lokasi,), daemon=True).start()
        self.jadwal = self.tab_jual.after(100, self.ambil_hasil)

    def deteksi_foto(self, lokasi):
        try:
            nama, skor = self.scanner.deteksi(lokasi)
            self.antrian.put((nama, skor, ""))
        except Exception as galat:
            self.antrian.put(("", 0, str(galat) or galat.__class__.__name__))

    def ambil_hasil(self):
        self.jadwal = None
        try:
            nama, skor, galat = self.antrian.get_nowait()
        except Empty:
            self.jadwal = self.tab_jual.after(100, self.ambil_hasil)
            return
        self.tombol_foto.configure(state="normal")
        if galat:
            self.hasil.configure(text="Deteksi foto gagal.")
            messagebox.showerror("Deteksi foto gagal", galat, parent=self.tab_jual)
            return
        alasan = self.scanner.alasan_penolakan(nama, skor)
        self.teks_deteksi = f"{nama} · {skor:.2%}"
        if alasan:
            self.hasil.configure(text=self.teks_deteksi + "\n" + alasan)
            return
        self.produk_terdeteksi = nama
        self.lihat_hasil_produk()

    def hentikan_pemeriksaan(self):
        if self.jadwal is not None:
            self.tab_jual.after_cancel(self.jadwal)
            self.jadwal = None

    def lihat_hasil_produk(self):
        if not self.produk_terdeteksi:
            return
        try:
            produk = self.db.cari_produk(self.produk_terdeteksi)
        except ValueError as galat:
            self.hasil.configure(text=self.teks_deteksi + "\n" + str(galat))
            self.tombol_produk.configure(state="disabled")
            return
        stok = produk.ambil_stok()
        self.hasil.configure(text=f"{self.teks_deteksi}\n{rupiah(produk.ambil_harga())} · Stok {stok}")
        self.tombol_produk.configure(state="normal" if stok > 0 else "disabled")

    def lihat_paket(self, event=None):
        indeks = self.pilihan_paket.current()
        if indeks >= 0:
            paket = self.paket[indeks]
            komponen = self.db.komponen_paket(paket["id"])
            stok = 0
            if komponen:
                stok = min(produk["stok"] // produk["jumlah"] for produk in komponen)
            self.detail_paket.configure(text=f"{rupiah(paket['harga'])} · Stok {stok} paket")

    def muat_persediaan(self):
        self.lihat_hasil_produk()
        indeks = self.pilihan_paket.current()
        self.paket = self.db.daftar_paket()
        self.pilihan_paket["values"] = [paket["nama"] for paket in self.paket]
        if self.paket:
            self.pilihan_paket.current(max(0, indeks))
            self.lihat_paket()

        self.katalog.delete(*self.katalog.get_children())
        self.daftar_produk = {}
        for produk in self.db.daftar_produk():
            kunci = str(produk.ambil_id())
            self.daftar_produk[kunci] = produk
            self.katalog.insert("", "end", iid=kunci, values=(
                produk.ambil_nama(), produk.ambil_kategori(), rupiah(produk.ambil_harga()),
                produk.ambil_stok(),
            ))
        self.spesifikasi.configure(text="Pilih produk untuk melihat spesifikasinya.")
        daftar = []
        for paket in self.paket:
            isi = []
            for komponen in self.db.komponen_paket(paket["id"]):
                isi.append(komponen["nama"] + " × " + str(komponen["jumlah"]))
            daftar.append(f"{paket['nama']} · {rupiah(paket['harga'])}\n" + ", ".join(isi))
        self.info_paket.configure(text="\n\n".join(daftar))

    def lihat_spesifikasi(self, event=None):
        pilihan = self.katalog.selection()
        if pilihan:
            produk = self.daftar_produk[pilihan[0]]
            self.spesifikasi.configure(text=produk.ambil_spesifikasi())

    def tambah_produk(self):
        if self.produk_terdeteksi:
            try:
                self.transaksi.tambah_produk(self.produk_terdeteksi, self.jumlah_produk.get())
            except ValueError as galat:
                messagebox.showwarning("Produk belum ditambahkan", str(galat), parent=self.tab_jual)
                return
            self.muat_keranjang()

    def tambah_paket(self):
        indeks = self.pilihan_paket.current()
        if indeks >= 0:
            try:
                self.transaksi.tambah_paket(self.paket[indeks]["id"], self.jumlah_paket.get())
            except ValueError as galat:
                messagebox.showwarning("Paket belum ditambahkan", str(galat), parent=self.tab_jual)
                return
            self.muat_keranjang()

    def muat_keranjang(self):
        self.keranjang.delete(*self.keranjang.get_children())
        self.kunci_keranjang = {}
        for nomor, item in enumerate(self.transaksi.ambil_keranjang()):
            kunci, nama, harga, jumlah, komponen = item
            self.kunci_keranjang[str(nomor)] = kunci
            self.keranjang.insert("", "end", iid=str(nomor),
                                 values=(nama, jumlah, rupiah(harga), rupiah(harga * jumlah)))
        self.total.configure(text="Total " + rupiah(self.transaksi.total()))

    def hapus(self):
        pilihan = pilihan_tabel(self.keranjang, "Pilih barang di keranjang.")
        if pilihan is not None:
            self.transaksi.hapus(self.kunci_keranjang[pilihan])
            self.muat_keranjang()

    def bayar(self):
        total = self.transaksi.total()
        try:
            nomor = self.transaksi.bayar(self.uang.get())
        except ValueError as galat:
            messagebox.showwarning("Pembayaran belum disimpan", str(galat), parent=self.tab_jual)
            self.muat_persediaan()
            return
        self.kembalian.configure(text="Kembalian " + rupiah(int(self.uang.get()) - total))
        self.uang.delete(0, "end")
        self.muat_keranjang()
        self.muat_persediaan()
        self.riwayat.segarkan()
        tampilkan_struk(self.tab_jual, self.db, self.pengguna, nomor)
