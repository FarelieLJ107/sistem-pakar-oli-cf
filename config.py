"""Konfigurasi aplikasi Sistem Pakar Rekomendasi Oli Sepeda Motor.

Berisi lokasi file data, palet warna tema Dark Black + Cyan, ukuran jendela,
font, padding, skala keyakinan pengguna, dan konstanta lain agar nilai yang
sama tidak diulang di seluruh program. Modul ini tidak mengimpor tkinter.
"""

import os

# ---------------------------------------------------------------------------
# Lokasi file
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
PATH_KNOWLEDGE_BASE = os.path.join(DATA_DIR, "knowledge_base.json")
PATH_RIWAYAT = os.path.join(DATA_DIR, "riwayat_konsultasi.json")
PATH_ADMIN_CONFIG = os.path.join(DATA_DIR, "admin_config.json")
PATH_ICON = os.path.join(BASE_DIR, "assets", "icon.png")

# ---------------------------------------------------------------------------
# Identitas aplikasi
# ---------------------------------------------------------------------------
NAMA_APLIKASI = "Sistem Pakar Rekomendasi Oli Sepeda Motor"
DESKRIPSI_APLIKASI = (
    "Membantu memilih jenis oli berdasarkan jenis motor, intensitas penggunaan, "
    "dan kondisi mesin."
)
IDENTITAS_METODE = "Forward Chaining + Certainty Factor (CF)"

# ---------------------------------------------------------------------------
# Ukuran jendela
# ---------------------------------------------------------------------------
UKURAN_JENDELA = "1100x760"
UKURAN_HASIL = "560x680"
UKURAN_DETAIL = "720x640"

# ---------------------------------------------------------------------------
# Palet warna (tema Dark Black + Cyan)
# ---------------------------------------------------------------------------
BG = "#0B0F14"
PANEL = "#111820"
INPUT = "#0D1117"
CYAN = "#22D3EE"
TEXT = "#E5E7EB"
MUTED = "#9CA3AF"
DANGER = "#F87171"
DARK_TEXT = "#04131A"
BORDER = "#2A3A4C"
CYAN_HOVER = "#67E8F9"
DANGER_HOVER = "#FCA5A5"
SELEKSI = "#164E63"

# ---------------------------------------------------------------------------
# Font dan padding
# ---------------------------------------------------------------------------
FONT_FAMILY = "Segoe UI"
FONT_MONO_FAMILY = "Consolas"
FONT = (FONT_FAMILY, 10)
FONT_KECIL = (FONT_FAMILY, 9)
FONT_TEBAL = (FONT_FAMILY, 10, "bold")
FONT_JUDUL = (FONT_FAMILY, 16, "bold")
FONT_SUBJUDUL = (FONT_FAMILY, 12, "bold")
FONT_MONO = (FONT_MONO_FAMILY, 9)

PAD = 8
PAD_KECIL = 4

# ---------------------------------------------------------------------------
# Certainty Factor
# ---------------------------------------------------------------------------
# Pemetaan pilihan keyakinan pengguna -> nilai CF user (satu-satunya sumber).
SKALA_KEYAKINAN = (
    ("Tidak Yakin", 0.2),
    ("Kurang Yakin", 0.4),
    ("Cukup Yakin", 0.6),
    ("Yakin", 0.8),
    ("Sangat Yakin", 1.0),
)
LABEL_KEYAKINAN = tuple(label for label, _ in SKALA_KEYAKINAN)

# Jenis motor hanya menentukan spesifikasi JASO; CF user-nya otomatis 1,0.
CF_JENIS_MOTOR = 1.0

# ---------------------------------------------------------------------------
# Basis pengetahuan
# ---------------------------------------------------------------------------
KATEGORI_JENIS_MOTOR = "jenis_motor"
KATEGORI_INTENSITAS = "intensitas"
KATEGORI_KONDISI = "kondisi_mesin"
KATEGORI_FAKTOR = (KATEGORI_JENIS_MOTOR, KATEGORI_INTENSITAS, KATEGORI_KONDISI)
LABEL_KATEGORI = {
    KATEGORI_JENIS_MOTOR: "Jenis Motor",
    KATEGORI_INTENSITAS: "Intensitas Penggunaan",
    KATEGORI_KONDISI: "Kondisi Mesin",
}

# Tipe input yang diizinkan untuk tiap kategori faktor.
TIPE_INPUT_PER_KATEGORI = {
    KATEGORI_JENIS_MOTOR: ("single",),
    KATEGORI_INTENSITAS: ("single",),
    KATEGORI_KONDISI: ("multi", "exclusive"),
}

KODE_JASO = ("MA", "MA1", "MA2", "MB")
OPERATOR_ATURAN = ("AND", "OR")

# ---------------------------------------------------------------------------
# Lain-lain
# ---------------------------------------------------------------------------
FORMAT_TANGGAL = "%Y-%m-%d %H:%M:%S"
PREFIX_ID_KONSULTASI = "KNS"

# Keamanan password admin (PBKDF2-HMAC-SHA256 dengan salt acak).
ALGORITMA_HASH = "pbkdf2_sha256"
PBKDF2_ITERASI = 200_000
PANJANG_SALT = 16
PANJANG_MIN_PASSWORD = 6
