# CLAUDE.md — Sistem Pakar Pemilihan Oli Sepeda Motor (Certainty Factor)

Panduan untuk Claude Code saat bekerja di repository ini. Baca juga `docs/SPESIFIKASI.md` sebelum menulis kode.

## Konteks
- Tugas Akhir mata kuliah Sistem Berbasis Pengetahuan (SBP), Kelompok 3, kelas R7K, Teknik Informatika Universitas Indraprasta PGRI.
- Aplikasi = prototype (BAB 6 laporan). Fokus penilaian: konsep SBP (basis pengetahuan, mesin inferensi, antarmuka, subsistem penjelasan) dan metode Certainty Factor.

## Aturan teknologi (WAJIB)
- Python 3 + Tkinter/ttk untuk GUI desktop, file JSON sebagai penyimpanan. Mengikuti contoh project dosen.
- Hanya library bawaan Python (tkinter, json, datetime, re, unittest). Jangan menambah dependency pip.
- Jangan mengganti ke framework lain (NiceGUI, Streamlit, Flask, PyQt, dll.).

## Struktur proyek
```
app_tkinter.py            # GUI + application layer (validasi, alur, navigasi tab)
inferensi.py              # mesin inferensi: forward chaining + Certainty Factor (tanpa import tkinter)
penyimpanan.py            # baca/tulis & validasi JSON
data/basis_pengetahuan.json
data/riwayat_konsultasi.json
tests/test_inferensi.py   # unittest untuk perhitungan CF
docs/SPESIFIKASI.md       # spesifikasi lengkap
```
Pisahkan logika dari tampilan: `inferensi.py` dan `penyimpanan.py` tidak boleh mengimpor tkinter.

## Rumus CF (jangan diubah)
- CF(H,E) = CF_pakar × CF_user
- CF_kombinasi = CF1 + CF2 × (1 − CF1), diulang untuk aturan berikutnya pada rekomendasi yang sama
- Persentase = CF akhir × 100, tampilkan 2 desimal dengan koma (contoh 92,10%)
- Pembulatan hanya di tahap tampilan, bukan di tengah perhitungan.

## Cara menjalankan
- Aplikasi: `python app_tkinter.py`
- Tes: `python -m unittest discover -s tests -v`
- Lingkungan cloud tidak punya layar: jangan menjalankan GUI di sana, cukup jalankan tes dan `python -c "import app_tkinter"` jika perlu cek sintaks.

## Konvensi
- Komentar, docstring, label UI, dan pesan error dalam bahasa Indonesia.
- Nilai CF pakar di JSON masih CONTOH (belum hasil wawancara mekanik). Beri `"keterangan": "nilai contoh"` di metadata; jangan dianggap data final.
- Setiap perubahan pada rumus atau struktur JSON harus diikuti pembaruan tes dan `docs/SPESIFIKASI.md`.
- Commit kecil dengan pesan berbahasa Indonesia yang jelas.
