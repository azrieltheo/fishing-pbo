import sqlite3
import tkinter as tk
from datetime import date
from tkinter import messagebox, simpledialog, ttk

from admin import HalamanAdmin, buat_tabel
from database import Database
from kasir import HalamanKasir
from produk import rupiah
from transaksi import riwayat


class Aplikasi:
    def __init__(self, jendela, db):
        self.jendela = jendela
        self.db = db
        self.pengguna = None
        self.jendela.title("Fishing Equipment Store Management System")
        self.jendela.geometry("1000x720")
        self.jendela.minsize(820, 650)
        self.jendela.configure(background="#eaf1f1")
        gaya = ttk.Style(jendela)
        gaya.theme_use("clam")
        gaya.configure(".", font=("Segoe UI", 10), foreground="#18343b", background="#f6faf9")
        gaya.configure("TButton", padding=(11, 6), background="#e2efec")
        gaya.configure("Utama.TButton", background="#176653", foreground="white")
        gaya.map("Utama.TButton", background=[("active", "#25836e")])
        gaya.configure("Judul.TLabel", font=("Segoe UI", 21, "bold"), foreground="#123e42")
        gaya.configure("Bagian.TLabel", font=("Segoe UI", 11, "bold"))
        gaya.configure("Peringatan.TLabel", foreground="#9d391d")
        gaya.configure("Treeview", rowheight=28, fieldbackground="white", background="white")
        gaya.configure("Treeview.Heading", background="#dbece8", font=("Segoe UI", 10, "bold"))
        gaya.map("Treeview", background=[("selected", "#226d61")],
                 foreground=[("selected", "white")])
        gaya.configure("TNotebook", borderwidth=0)
        gaya.configure("TNotebook.Tab", padding=(14, 8), background="#e2efec")
        gaya.map("TNotebook.Tab", background=[("selected", "#c6e2d9")])
        self.halaman = ttk.Frame(jendela, padding=18)
        self.halaman.pack(fill="both", expand=True, padx=10, pady=10)
        self.tampilkan_login()

    def kosongkan(self):
        for widget in self.halaman.winfo_children():
            widget.destroy()

    def tampilkan_login(self):
        self.kosongkan()
        panel = ttk.Frame(self.halaman, padding=25)
        panel.place(relx=0.5, rely=0.43, anchor="center")
        ttk.Label(panel, text="Fishing Equipment Store", style="Judul.TLabel").pack(anchor="w")
        ttk.Label(panel, text="Masuk untuk mengelola toko atau memproses penjualan.").pack(
            anchor="w", pady=(3, 20)
        )
        ttk.Label(panel, text="Username").pack(anchor="w")
        self.username = ttk.Entry(panel)
        self.username.pack(fill="x", pady=(4, 12))
        ttk.Label(panel, text="Password").pack(anchor="w")
        self.password = ttk.Entry(panel, show="*")
        self.password.pack(fill="x", pady=(4, 14))
        self.pesan_login = ttk.Label(panel, style="Peringatan.TLabel")
        self.pesan_login.pack(anchor="w")
        ttk.Button(panel, text="Masuk", command=self.masuk, style="Utama.TButton").pack(
            fill="x", pady=(10, 0)
        )
        self.username.bind("<Return>", self.masuk)
        self.password.bind("<Return>", self.masuk)
        self.username.focus_set()

    def masuk(self, event=None):
        try:
            self.pengguna = self.db.masuk(self.username.get(), self.password.get())
        except ValueError as galat:
            self.pesan_login.configure(text=str(galat))
            self.password.select_range(0, "end")
            self.password.focus_set()
            return
        self.tampilkan_toko()

    def tampilkan_toko(self):
        self.kosongkan()
        atas = ttk.Frame(self.halaman)
        atas.pack(fill="x", pady=(0, 12))
        ttk.Label(atas, text="Fishing Equipment Store", style="Judul.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        atas.columnconfigure(0, weight=1)
        ttk.Label(atas, text=self.pengguna.peran() + " · " + self.pengguna.ambil_username()).grid(
            row=1, column=0, sticky="w"
        )
        ttk.Button(atas, text="Ubah password", command=self.ubah_password).grid(row=0, column=1, padx=6)
        ttk.Button(atas, text="Keluar", command=self.keluar).grid(row=0, column=2)
        self.peringatan = ttk.Label(self.halaman, style="Peringatan.TLabel", wraplength=780)
        self.peringatan.pack(fill="x", pady=(0, 8))
        self.notebook = ttk.Notebook(self.halaman)
        self.notebook.pack(fill="both", expand=True)
        self.dashboard = ttk.Frame(self.notebook, padding=14)
        self.notebook.add(self.dashboard, text="Dashboard")
        self.ringkasan = ttk.Label(self.dashboard, style="Bagian.TLabel")
        self.ringkasan.pack(anchor="w", pady=(0, 14))
        ttk.Label(self.dashboard, text="Stok minimum", style="Bagian.TLabel").pack(anchor="w")
        self.tabel_stok = buat_tabel(self.dashboard, ("Produk", "Stok tersedia", "Batas minimum"),
                                    (245, 125, 130))

        # Method peran() dipanggil pada objek Admin atau Kasir dengan cara yang sama.
        if self.pengguna.peran() == "Admin":
            self.tampilan = HalamanAdmin(self.notebook, self.db, self.pengguna, self.muat_dashboard)
        else:
            self.tampilan = HalamanKasir(self.notebook, self.db, self.pengguna)
        self.db.pengamat_stok.daftar(self.stok_berubah)
        self.notebook.bind("<<NotebookTabChanged>>", self.ganti_tab)
        self.muat_dashboard()

    def ganti_tab(self, event=None):
        if self.notebook.select() == str(self.dashboard):
            self.muat_dashboard()

    def muat_dashboard(self):
        hari = date.today().isoformat()
        transaksi = riwayat(self.db, self.pengguna, hari, hari)
        total = 0
        for data in transaksi:
            total += data["total"]
        self.ringkasan.configure(
            text=f"{len(self.db.daftar_produk())} jenis produk  ·  "
                 f"{len(transaksi)} transaksi hari ini  ·  Penjualan {rupiah(total)}"
        )
        produk = self.db.stok_minimum()
        self.tabel_stok.delete(*self.tabel_stok.get_children())
        for barang in produk:
            self.tabel_stok.insert("", "end", values=(barang.ambil_nama(), barang.ambil_stok(),
                                                     barang.ambil_batas_stok()))
        self.tampilkan_peringatan(produk)

    def stok_berubah(self, produk):
        self.muat_dashboard()

    def tampilkan_peringatan(self, produk):
        nama = []
        for barang in produk:
            nama.append(f"{barang.ambil_nama()} ({barang.ambil_stok()})")
        if nama:
            self.peringatan.configure(text="Stok minimum: " + ", ".join(nama))
        else:
            self.peringatan.configure(text="")

    def ubah_password(self):
        lama = simpledialog.askstring("Ubah password", "Password sekarang", show="*", parent=self.jendela)
        if lama is None:
            return
        baru = simpledialog.askstring("Ubah password", "Password baru (minimal 8 karakter)",
                                      show="*", parent=self.jendela)
        if baru is None:
            return
        try:
            self.db.ganti_password(self.pengguna, lama, baru)
        except ValueError as galat:
            messagebox.showwarning("Password belum diubah", str(galat), parent=self.jendela)
            return
        messagebox.showinfo("Password diperbarui", "Password berhasil diubah.", parent=self.jendela)

    def keluar(self):
        if isinstance(self.tampilan, HalamanKasir):
            self.tampilan.hentikan_pemeriksaan()
        self.db.pengamat_stok.hapus(self.stok_berubah)
        self.pengguna = None
        self.tampilkan_login()


def main():
    jendela = tk.Tk()
    try:
        database = Database.ambil_instance()
    except sqlite3.Error as galat:
        jendela.withdraw()
        messagebox.showerror("Database tidak dapat dibuka", str(galat), parent=jendela)
        jendela.destroy()
        return
    try:
        Aplikasi(jendela, database)
        jendela.mainloop()
    finally:
        database.ambil_koneksi().close()


if __name__ == "__main__":
    main()
