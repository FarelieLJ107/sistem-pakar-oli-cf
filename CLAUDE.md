# CLAUDE.md — Sistem Pakar Rekomendasi Oli Sepeda Motor (Certainty Factor)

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
main.py                   # entry point: cek dependensi, siapkan data, jalankan App
app_tkinter.py            # GUI + controller (App, tab-tab, jendela hasil)
inferensi.py              # mesin Certainty Factor: pencocokan aturan, CF, kombinasi, filter JASO
data_manager.py           # baca/tulis JSON atomik, riwayat, versi basis, hash password admin
validasi.py               # validasi customer, faktor konsultasi, dan basis pengetahuan
config.py                 # warna, ukuran, font, padding, skala keyakinan, path file
data/knowledge_base.json  # basis pengetahuan (versi naik setiap perubahan admin)
data/riwayat_konsultasi.json, data/admin_config.json  # dibuat saat runtime, tidak di-commit
assets/icon.png
tests/                    # unittest: inferensi, validasi, data_manager, gui (dilewati tanpa layar)
docs/SPESIFIKASI.md       # spesifikasi lengkap
```
Pisahkan logika dari tampilan: hanya `app_tkinter.py` dan `main.py` yang boleh mengimpor tkinter.

## Metodologi (jangan diubah tanpa persetujuan)
- Metode sistem pakar hanya Certainty Factor. Jangan menyebut Forward/Backward Chaining sebagai metode di kode, UI, maupun dokumen; pencocokan aturan hanyalah pengolahan basis pengetahuan.
- Jenis motor hanya menentukan spesifikasi JASO (Matic → MB, Bebek/Sport → MA atau MA2), bukan evidence CF.
- Intensitas dan kondisi mesin = evidence untuk hipotesis Oli Mineral / Semi-sintetis / Sintetis.
- CF = peringkat; filter spesifikasi JASO = kelayakan kandidat akhir.
- Aturan dengan kondisi jenis motor ditolak validasi.

## Rumus CF (jangan diubah)
- CF(H,E) = CF_pakar × CF_user
- CF_kombinasi = CF1 + CF2 × (1 − CF1), diulang untuk aturan berikutnya pada rekomendasi yang sama
- Persentase = CF akhir × 100, tampilkan 2 desimal dengan koma (contoh 92,10%)
- Pembulatan hanya di tahap tampilan, bukan di tengah perhitungan.

## Cara menjalankan
- Aplikasi: `python main.py` (atau `python app_tkinter.py`)
- Tes: `python -m unittest discover -s tests -v`
- Lingkungan cloud tidak punya layar dan Python bawaannya tanpa tkinter. Untuk uji GUI di sana gunakan `xvfb-run` dengan interpreter yang memiliki tkinter (mis. `python3.12` setelah `apt-get install python3-tk`), dan jalankan pada salinan folder agar file data asli tidak berubah.

## Konvensi
- Komentar, docstring, label UI, dan pesan error dalam bahasa Indonesia.
- Nilai CF pakar, `spesifikasi_jaso` tiap jenis oli, serta SAE/interval di JSON masih CONTOH (belum hasil wawancara mekanik). Beri `"keterangan": "nilai contoh"` di metadata; jangan dianggap data final.
- Setiap aturan dan rekomendasi punya `status_validasi` ("belum divalidasi" / "tervalidasi"). Jangan mengubahnya menjadi "tervalidasi" tanpa konfirmasi pakar; hasil yang memakai data belum tervalidasi wajib diberi peringatan.
- Hasil audit terhadap master prompt: `docs/AUDIT.md`.
- Setiap perubahan pada rumus atau struktur JSON harus diikuti pembaruan tes dan `docs/SPESIFIKASI.md`.
- Commit kecil dengan pesan berbahasa Indonesia yang jelas.
