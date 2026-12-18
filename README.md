# Fishing Equipment Store Management System

Aplikasi desktop Tkinter untuk pengelolaan toko perlengkapan memancing. Data toko tersimpan di SQLite dan deteksi foto memakai model Keras yang telah tersedia.

## Menjalankan aplikasi

Dari PowerShell, pindah ke folder proyek lalu jalankan perintah berikut. Lingkungan yang diuji menggunakan Python 3.10.6, Tk 8.6, dan TensorFlow 2.15.1.

```powershell
cd C:\laragon\www\fishing-simple
python -m pip install -r requirements.txt
python main.py
```

Instalasi dependensi cukup dilakukan sekali. SQLite dan Tkinter sudah tersedia di instalasi Python yang diuji. Jika `toko.sqlite3` belum ada, aplikasi membuat database, dua akun awal, 10 jenis produk, dan tiga paket saat pertama dijalankan. Data awal memakai harga dan spesifikasi contoh, dengan stok 20 dan batas minimum 5 untuk setiap jenis produk.

| Peran | Username awal | Password awal |
| --- | --- | --- |
| Admin | `admin` | `Admin123!` |
| Kasir | `kasir` | `Kasir123!` |

Gunakan tombol **Ubah password** untuk mengganti password awal setelah masuk.

## Penggunaan

- **Admin** dapat melihat dashboard, mengubah kategori, harga, stok, batas minimum, dan spesifikasi pada tab **Produk**. Nama 10 jenis produk mengikuti label model. Tab **Akun kasir** menyediakan pembuatan akun, reset password, serta pengaktifan dan penonaktifan akun. Tab **Riwayat & laporan** memuat jumlah transaksi dan nilai penjualan berdasarkan rentang tanggal.
- **Kasir** membuka tab **Penjualan**, mengunggah foto, lalu melihat nama hasil deteksi dan persentase kecocokan. Hasil `Unknown` dan skor di bawah 85% ditolak. Untuk hasil yang diterima, harga dan stok ditampilkan dari SQLite. Kasir mengisi jumlah, menambahkan produk atau paket, lalu memasukkan uang tunai dalam rupiah tanpa pemisah ribuan. Tombol **Bayar & buka struk** menampilkan kembalian serta struk yang dapat disimpan sebagai teks.
- **Stok paket** dihitung dari stok komponennya. Produk satuan dan paket yang menggunakan komponen yang sama memakai persediaan bersama. Pembayaran menyimpan transaksi dan mengurangi stok dalam satu transaksi SQLite. Struk ditampilkan setelah penyimpanan berhasil dan bisa dibuka kembali dari riwayat.
- **Teknik & rekomendasi** mencakup pelampung, casting, dan dasaran. Pilihan kondisi memancing menentukan rekomendasi paket dengan aturan `if/elif/else`. Kasir dapat melihat spesifikasi dan isi paket di **Katalog & paket**.

## Lokasi file

Semua file berada langsung di `C:\laragon\www\fishing-simple`.

| File | Isi utama |
| --- | --- |
| [main.py](main.py) | `Aplikasi`, login, dashboard, dan navigasi |
| [admin.py](admin.py) | `HalamanAdmin`, `TampilanRiwayat`, teknik, rekomendasi, dan tampilan struk |
| [kasir.py](kasir.py) | `HalamanKasir`, unggah foto, katalog, keranjang, dan pembayaran |
| [database.py](database.py) | `Database`, skema SQLite, data awal, akun, produk, dan paket |
| [produk.py](produk.py) | `Produk`, validasi bilangan bulat, dan format rupiah |
| [pengguna.py](pengguna.py) | `Pengguna`, `Admin`, `Kasir`, dan hashing password |
| [transaksi.py](transaksi.py) | `Transaksi`, pengurangan stok, riwayat, dan isi struk |
| [scanner.py](scanner.py) | `Scanner`, praproses Pillow, inferensi Keras, dan aturan penolakan |
| [patterns.py](patterns.py) | `PabrikPengguna` dan `PengamatStok` |
| [toko.sqlite3](toko.sqlite3) | Database toko |
| [keras_model.h5](keras_model.h5) dan [labels.txt](labels.txt) | Model dan label yang digunakan langsung tanpa pelatihan ulang |
| [requirements.txt](requirements.txt) | Dependensi yang dipasang melalui pip |

## Penerapan OOP dan design pattern

| Konsep | Class, method, dan baris kode | Penjelasan |
| --- | --- | --- |
| Class dan Object | `Produk` di `produk.py:15`, dibuat oleh `Database.daftar_produk()` di `database.py:158`. `Pengguna` di `pengguna.py:32`, objek turunannya dibuat oleh `PabrikPengguna.buat()` di `patterns.py:6`. `Transaksi` di `transaksi.py:6`, dibuat di `kasir.py:17`. | Objek produk mewakili satu barang, objek pengguna mewakili akun yang masuk, dan objek transaksi menyimpan keranjang sesi kasir. |
| Attribute dan Method | `Produk.__init__()` di `produk.py:16`, `Produk.ambil_harga()` di `produk.py:40`, dan `Transaksi.total()` di `transaksi.py:15`. | `self` mengacu pada objek yang sedang dipakai. Method membaca atau memperbarui atribut objek tersebut. |
| Encapsulation | `Produk.ambil_harga()` dan `Produk.atur_harga()` di `produk.py:40–44`. `Produk.ambil_stok()` dan `Produk.atur_stok()` di `produk.py:46–50`. Atribut identitas pengguna di `pengguna.py:33–41` dan keranjang transaksi di `transaksi.py:7–13`. | Atribut memakai awalan `__`. Setter harga menolak nilai di bawah 1 dan setter stok menolak stok negatif. |
| Inheritance | `class Admin(Pengguna)` di `pengguna.py:48` dan `class Kasir(Pengguna)` di `pengguna.py:53`. | Kedua class turunan memakai atribut identitas dan getter dari `Pengguna`. |
| Polymorphism | `Admin.peran()` di `pengguna.py:49` dan `Kasir.peran()` di `pengguna.py:54`. Pemanggilan di `Aplikasi.tampilkan_toko()`, `main.py:87` dan `main.py:105`. | Pemanggilan `peran()` yang sama memberi hasil sesuai class objek melalui overriding. |
| Abstraction | `Pengguna(ABC)` di `pengguna.py:32` dan `@abstractmethod` pada `peran()` di `pengguna.py:43–45`. | Class turunan wajib mengimplementasikan `peran()` sebelum dapat dibuat menjadi objek. |
| Singleton | `Database.__instance` dan `Database.ambil_instance()` di `database.py:31–38`. | Panggilan berikutnya dalam proses yang sama memakai objek dan koneksi SQLite yang sama. |
| Factory | `PabrikPengguna.buat()` di `patterns.py:6–12`, dipanggil di `database.py:117`. | Factory memilih dan membuat objek `Admin` atau `Kasir` berdasarkan peran akun. |
| Observer | `PengamatStok.daftar()` dan `beri_tahu()` di `patterns.py:19–34`. Pendaftaran di `main.py:109`, perubahan dari Admin di `database.py:178`, dan perubahan dari penjualan di `transaksi.py:100`. | Pengamat menerima daftar produk yang stoknya mencapai atau berada di bawah batas minimum setelah perubahan tersimpan. Dashboard menampilkan peringatan. |

Password disimpan sebagai hash PBKDF2-HMAC-SHA256 dengan salt acak di `pengguna.py:16–29`. Contoh SQL berparameter ada di `Database.masuk()` pada `database.py:111–117`. Bagian pembayaran atomik dan pengecekan ulang stok ada di `Transaksi.bayar()` pada `transaksi.py:60–101`.

## Pengujian

Pengujian menggunakan gambar sintetis dan database sementara. Gambar joran diterima oleh model asli dengan kecocokan 99,90%, sedangkan gambar putih ditolak pada 47,61%. Pengujian mencakup login dua peran, pengelolaan akun, keranjang produk dan paket, pembayaran Rp400.000 untuk total Rp375.000, kembalian Rp25.000, penyimpanan struk, pengurangan stok, notifikasi batas minimum, dan filter riwayat. Percobaan pembayaran dengan salah satu stok komponen habis membatalkan seluruh perubahan.

Penolakan kelas `Unknown` diperiksa langsung dengan memasukkan label tersebut dan skor 99% ke method `Scanner.alasan_penolakan()`. Sampel gambar sintetis yang dicoba belum menghasilkan kelas `Unknown` dari model.
