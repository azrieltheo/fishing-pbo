from abc import ABC, abstractmethod
from hashlib import pbkdf2_hmac
from hmac import compare_digest
from secrets import token_hex


def validasi_username(username):
    username = username.strip().lower()
    if not 3 <= len(username) <= 30:
        raise ValueError("Username harus berisi 3 sampai 30 karakter.")
    if not username.isascii() or not username.replace("_", "a").isalnum():
        raise ValueError("Username hanya boleh berisi huruf, angka, dan garis bawah.")
    return username


def hash_password(password, salt=None):
    if salt is None:
        if not 8 <= len(password) <= 128:
            raise ValueError("Password harus berisi 8 sampai 128 karakter.")
        salt = token_hex(16)
    hasil = pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 600000)
    return salt + "$" + hasil.hex()


def cocok_password(password, hash_tersimpan):
    if len(password) > 128:
        return False
    salt = hash_tersimpan.split("$")[0]
    return compare_digest(hash_password(password, salt), hash_tersimpan)


class Pengguna(ABC):
    def __init__(self, id_pengguna, username):
        self.__id = id_pengguna
        self.__username = username

    def ambil_id(self):
        return self.__id

    def ambil_username(self):
        return self.__username

    @abstractmethod
    def peran(self):
        pass


class Admin(Pengguna):
    def peran(self):
        return "Admin"


class Kasir(Pengguna):
    def peran(self):
        return "Kasir"
