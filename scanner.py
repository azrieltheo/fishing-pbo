from math import isfinite
from pathlib import Path

from PIL import Image, ImageOps


FOLDER = Path(__file__).resolve().parent
AMBANG = 0.85


class Scanner:
    def __init__(self):
        self.__model = None
        self.__label = {}

    def __muat_model(self):
        from tensorflow.keras.models import load_model

        label = {}
        with open(FOLDER / "labels.txt", encoding="utf-8-sig") as file:
            for baris in file:
                if baris.strip():
                    nomor, nama = baris.split(maxsplit=1)
                    label[int(nomor)] = nama.strip()
        model = load_model(FOLDER / "keras_model.h5", compile=False)
        if set(label) != set(range(model.output_shape[-1])):
            raise ValueError("Jumlah atau nomor label tidak sesuai dengan model AI.")
        self.__label = label
        self.__model = model

    def deteksi(self, lokasi):
        import numpy as np

        if self.__model is None:
            self.__muat_model()
        with Image.open(lokasi) as gambar:
            # Model menggunakan RGB 224 x 224 dengan piksel antara -1 dan 1.
            gambar = ImageOps.exif_transpose(gambar).convert("RGB")
            lebar = self.__model.input_shape[2]
            tinggi = self.__model.input_shape[1]
            gambar = ImageOps.fit(gambar, (lebar, tinggi), Image.Resampling.LANCZOS)
            piksel = np.asarray(gambar, dtype=np.float32) / 127.5 - 1
        hasil = self.__model(piksel[np.newaxis], training=False).numpy()[0]
        indeks = int(np.argmax(hasil))
        return self.__label[indeks], float(hasil[indeks])

    def alasan_penolakan(self, nama, skor):
        if nama.casefold() == "unknown":
            return "Foto ditolak karena hasilnya Unknown."
        if not isfinite(skor) or skor < AMBANG:
            return "Foto ditolak karena kecocokan di bawah 85%."
        return ""
