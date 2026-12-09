"""Pengelolaan file JSON: basis pengetahuan, riwayat konsultasi, konfigurasi admin.

Prinsip keamanan data:
- Semua file dibaca/ditulis dengan encoding UTF-8.
- Penulisan memakai file sementara di folder yang sama lalu ``os.replace``
  (atomik), sehingga file lama tidak rusak bila aplikasi terhenti di tengah
  penulisan.
- File JSON yang rusak TIDAK ditimpa atau dihapus otomatis; fungsi melempar
  ``DataError`` dengan pesan yang jelas.
- Password admin disimpan sebagai hash PBKDF2-HMAC-SHA256 dengan salt acak.

Modul ini tidak mengimpor tkinter.
"""

import copy
import hashlib
import hmac
import json
import os
import secrets
import tempfile

import config
import validasi


class DataError(Exception):
    """Kesalahan baca/tulis atau struktur file data."""


# ---------------------------------------------------------------------------
# Utilitas file
# ---------------------------------------------------------------------------
def _baca_json(path):
    """Baca file JSON. FileNotFoundError diteruskan; JSON rusak -> DataError."""
    nama = os.path.basename(path)
    try:
        with open(path, encoding="utf-8") as berkas:
            return json.load(berkas)
    except FileNotFoundError:
        raise
    except json.JSONDecodeError as e:
        raise DataError(
            f"File {nama} rusak (JSON tidak valid pada baris {e.lineno}, kolom {e.colno}). "
            "File tidak diubah oleh aplikasi; perbaiki isinya atau pulihkan dari cadangan."
        ) from e
    except UnicodeDecodeError as e:
        raise DataError(f"File {nama} tidak menggunakan encoding UTF-8.") from e
    except OSError as e:
        raise DataError(f"File {nama} tidak dapat dibaca: {e}") from e


def _tulis_json_atomik(path, data):
    """Tulis data ke file JSON secara atomik (file sementara + os.replace)."""
    folder = os.path.dirname(os.path.abspath(path))
    try:
        os.makedirs(folder, exist_ok=True)
        fd, path_sementara = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=folder)
    except OSError as e:
        raise DataError(f"Tidak dapat menyiapkan penulisan {os.path.basename(path)}: {e}") from e
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as berkas:
            json.dump(data, berkas, ensure_ascii=False, indent=2)
            berkas.write("\n")
            berkas.flush()
            os.fsync(berkas.fileno())
        os.replace(path_sementara, path)
    except BaseException as e:
        try:
            os.remove(path_sementara)
        except OSError:
            pass
        if isinstance(e, OSError):
            raise DataError(f"Gagal menyimpan {os.path.basename(path)}: {e}") from e
        raise


# ---------------------------------------------------------------------------
# Basis pengetahuan
# ---------------------------------------------------------------------------
def load_knowledge_base(path=None):
    """Muat dan validasi basis pengetahuan. Melempar DataError jika gagal."""
    path = path or config.PATH_KNOWLEDGE_BASE
    try:
        basis = _baca_json(path)
    except FileNotFoundError:
        raise DataError(
            f"File basis pengetahuan tidak ditemukan: {path}. "
            "Aplikasi tidak dapat berjalan tanpa basis pengetahuan."
        ) from None
    kesalahan = validasi.validasi_basis_pengetahuan(basis)
    if kesalahan:
        raise DataError("Basis pengetahuan tidak valid:\n- " + "\n- ".join(kesalahan))
    return basis


def naikkan_versi(versi):
    """Naikkan komponen terakhir versi: '1.0' -> '1.1', '1.9' -> '1.10'."""
    bagian = str(versi).split(".")
    if not bagian or not all(b.isdigit() for b in bagian):
        raise DataError(f"Format versi basis pengetahuan tidak dikenal: {versi!r}.")
    bagian[-1] = str(int(bagian[-1]) + 1)
    return ".".join(bagian)


def save_knowledge_base(basis, path=None, naikkan=True):
    """Validasi lalu simpan basis pengetahuan; versi dinaikkan bila ``naikkan``.

    Mengembalikan salinan basis yang tersimpan (dengan versi baru).
    """
    path = path or config.PATH_KNOWLEDGE_BASE
    kesalahan = validasi.validasi_basis_pengetahuan(basis)
    if kesalahan:
        raise DataError("Basis pengetahuan tidak valid:\n- " + "\n- ".join(kesalahan))
    baru = copy.deepcopy(basis)
    if naikkan:
        baru["versi"] = naikkan_versi(baru["versi"])
    _tulis_json_atomik(path, baru)
    return baru


# ---------------------------------------------------------------------------
# Riwayat konsultasi
# ---------------------------------------------------------------------------
def struktur_riwayat_default():
    return {"riwayat": []}


def _periksa_struktur_riwayat(data, path):
    nama = os.path.basename(path)
    if not isinstance(data, dict) or not isinstance(data.get("riwayat"), list):
        raise DataError(
            f"Struktur {nama} tidak sesuai (harus objek dengan kunci 'riwayat' berupa daftar). "
            "File tidak diubah oleh aplikasi."
        )
    for record in data["riwayat"]:
        if not isinstance(record, dict) or not isinstance(record.get("id"), str):
            raise DataError(f"Ada record di {nama} yang tidak memiliki ID. File tidak diubah.")


def load_riwayat(path=None):
    """Muat daftar riwayat. Jika file belum ada, dibuat dengan struktur default."""
    path = path or config.PATH_RIWAYAT
    try:
        data = _baca_json(path)
    except FileNotFoundError:
        _tulis_json_atomik(path, struktur_riwayat_default())
        return []
    _periksa_struktur_riwayat(data, path)
    return data["riwayat"]


def save_riwayat(riwayat, path=None):
    """Simpan seluruh daftar riwayat secara atomik."""
    path = path or config.PATH_RIWAYAT
    data = {"riwayat": list(riwayat)}
    _periksa_struktur_riwayat(data, path)
    _tulis_json_atomik(path, data)


def generate_id_konsultasi(riwayat, waktu):
    """Buat ID unik 'KNS-YYYYMMDD-NNN' berdasarkan nomor terbesar hari itu."""
    prefix = f"{config.PREFIX_ID_KONSULTASI}-{waktu:%Y%m%d}-"
    terbesar = 0
    for record in riwayat:
        rid = record.get("id", "")
        if rid.startswith(prefix) and rid[len(prefix):].isdigit():
            terbesar = max(terbesar, int(rid[len(prefix):]))
    return f"{prefix}{terbesar + 1:03d}"


def tambah_riwayat(record, path=None):
    """Tambahkan satu record riwayat. ID ganda ditolak."""
    riwayat = load_riwayat(path)
    if any(r.get("id") == record.get("id") for r in riwayat):
        raise DataError(f"ID konsultasi {record.get('id')} sudah ada.")
    riwayat.append(record)
    save_riwayat(riwayat, path)
    return record


def hapus_riwayat(id_konsultasi, path=None):
    """Hapus hanya record dengan ID tertentu lalu simpan."""
    riwayat = load_riwayat(path)
    sisa = [r for r in riwayat if r.get("id") != id_konsultasi]
    if len(sisa) == len(riwayat):
        raise DataError(f"Riwayat dengan ID {id_konsultasi} tidak ditemukan.")
    save_riwayat(sisa, path)


def daftar_intensitas(masukan):
    """Intensitas pada input riwayat sebagai list.

    Record baru menyimpan objek ``{nilai, cf_user}``; record lama menyimpan list.
    """
    nilai = masukan.get("intensitas")
    if isinstance(nilai, dict):
        return [nilai]
    return list(nilai or [])


def buat_record_riwayat(id_konsultasi, waktu, customer, proses):
    """Susun record riwayat berisi snapshot input, hasil, dan log proses.

    Riwayat menyimpan snapshot sehingga tidak dihitung ulang ketika basis
    pengetahuan berubah.
    """
    fakta = proses["fakta"]
    utama = proses["peringkat"][0] if proses["peringkat"] else None
    return {
        "id": id_konsultasi,
        "tanggal": waktu.strftime(config.FORMAT_TANGGAL),
        "customer": dict(customer),
        "input": {
            "jenis_motor": fakta["jenis_motor"]["nama"],
            "id_jenis_motor": fakta["jenis_motor"]["id"],
            "cf_jenis_motor": fakta["jenis_motor"]["cf_user"],
            "intensitas": next(
                ({"id": e["id"], "nilai": e["nama"], "cf_user": e["cf_user"]}
                 for e in fakta["evidence"] if e["kategori"] == config.KATEGORI_INTENSITAS),
                None,
            ),
            "kondisi_mesin": [
                {"id": e["id"], "nilai": e["nama"], "cf_user": e["cf_user"]}
                for e in fakta["evidence"] if e["kategori"] == config.KATEGORI_KONDISI
            ],
        },
        "hasil": {
            "spesifikasi": proses["spesifikasi"]["teks"],
            "peringkat": copy.deepcopy(proses["peringkat"]),
            "tereliminasi": copy.deepcopy(proses["tereliminasi"]),
            "tanpa_evidence": copy.deepcopy(proses["tanpa_evidence"]),
            "saran": copy.deepcopy(utama["saran"]) if utama else {},
            "peringatan_validasi": list(proses.get("peringatan_validasi", [])),
        },
        "penjelasan": {
            "aturan_cocok": copy.deepcopy(proses["aturan_cocok"]),
            "log_proses": proses["log_proses"],
            "kesimpulan": proses["kesimpulan"],
        },
        "versi_pengetahuan": proses["versi_pengetahuan"],
    }


# ---------------------------------------------------------------------------
# Konfigurasi admin (password hash + salt)
# ---------------------------------------------------------------------------
def buat_hash_password(password, salt=None, iterasi=None):
    """Hasilkan dict hash PBKDF2-HMAC-SHA256 dengan salt acak."""
    salt = salt if salt is not None else secrets.token_bytes(config.PANJANG_SALT)
    iterasi = iterasi or config.PBKDF2_ITERASI
    hasil = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterasi)
    return {
        "algoritma": config.ALGORITMA_HASH,
        "iterasi": iterasi,
        "salt": salt.hex(),
        "hash": hasil.hex(),
    }


def verifikasi_password(password, data_hash):
    """Bandingkan password dengan hash tersimpan (perbandingan waktu-konstan)."""
    try:
        if data_hash.get("algoritma") != config.ALGORITMA_HASH:
            return False
        salt = bytes.fromhex(data_hash["salt"])
        iterasi = int(data_hash["iterasi"])
        tersimpan = bytes.fromhex(data_hash["hash"])
    except (AttributeError, KeyError, TypeError, ValueError):
        return False
    hasil = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterasi)
    return hmac.compare_digest(hasil, tersimpan)


def load_admin_config(path=None):
    """Muat konfigurasi admin. Mengembalikan None jika password belum dibuat."""
    path = path or config.PATH_ADMIN_CONFIG
    try:
        data = _baca_json(path)
    except FileNotFoundError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("password"), dict):
        raise DataError("Struktur admin_config.json tidak sesuai. File tidak diubah.")
    return data


def simpan_password_admin(password, path=None):
    """Simpan password admin baru dalam bentuk hash + salt."""
    if not isinstance(password, str) or len(password) < config.PANJANG_MIN_PASSWORD:
        raise ValueError(f"Password minimal {config.PANJANG_MIN_PASSWORD} karakter.")
    path = path or config.PATH_ADMIN_CONFIG
    _tulis_json_atomik(path, {"password": buat_hash_password(password)})
