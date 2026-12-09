# Audit Proyek terhadap Master Prompt (versi lengkap, bagian 1–13)

Tanggal audit: 2026-12-09. Basis kode: commit `437869e`. Tidak ada kode yang diubah selama audit.

## 1. Ringkasan struktur proyek

| File | Baris | Isi |
|---|---|---|
| `main.py` | 71 | Entry point: cek tkinter, siapkan data, jalankan `App` |
| `app_tkinter.py` | 1521 | GUI: 4 tab + jendela hasil + detail riwayat, tema dark cyan |
| `inferensi.py` | 434 | Pencocokan aturan, CF, kombinasi, ranking, filter JASO, log |
| `data_manager.py` | 279 | JSON atomik, riwayat, ID konsultasi, versi basis, hash password |
| `validasi.py` | 432 | Validasi customer, No. HP, form konsultasi, basis pengetahuan |
| `config.py` | 144 | Warna, font, skala keyakinan, path |
| `data/knowledge_base.json` | — | 10 faktor, 3 rekomendasi, 12 aturan, versi 1.0 |
| `tests/` (3 file) | 526 | 65 unit test, semua lulus |

Semua file berada di dalam `data/` untuk JSON (bukan di root seperti contoh pada master prompt).

## 2. Fitur yang sudah sesuai

- Rumus CF(H,E) = CF_user × CF_pakar dan CFcombine = CF1 + CF2 × (1 − CF1), dihitung per hipotesis secara terpisah; pembulatan hanya saat tampilan.
- Hipotesis tanpa evidence tidak diberi nilai CF (dicatat sebagai "tanpa evidence").
- Evidence negatif ditolak; tidak ada rumus evidence negatif.
- Evidence ganda dicegah: aturan ganda (kondisi + THEN sama) ditolak validasi; satu faktor hanya sekali di working memory.
- Jenis motor hanya menentukan JASO (Matic → MB, Bebek/Sport → MA atau MA2), bukan evidence CF.
- Filter JASO setelah ranking; bila tidak ada kandidat, tampil pesan "Sistem belum dapat memberikan rekomendasi".
- Validasi nama, No. HP (08/62/+62, dinormalisasi ke 08…), merek/tipe, pilihan dan keyakinan.
- JSON ditulis atomik (file sementara + `os.replace`); JSON rusak tidak ditimpa, aplikasi menampilkan pesan.
- Password admin PBKDF2-SHA256 + salt; setiap operasi CRUD memeriksa hak akses.
- Riwayat menyimpan snapshot input, hasil, log, dan versi basis; tidak dihitung ulang.
- Versi basis naik setiap perubahan admin.
- GUI: 4 tab + Toplevel hasil 560×680, progressbar, tema dark cyan (clam), Treeview riwayat dengan kolom sesuai prompt.

## 3. Ketidaksesuaian yang ditemukan

| No | Temuan | Lokasi | Usulan |
|---|---|---|---|
| K1 | Forward Chaining masih disebut sebagai metode (dilarang bagian 2) | `config.IDENTITAS_METODE`, banner Konsultasi, metadata JSON, docstring `inferensi.py`, fungsi `forward_chaining`, README, CLAUDE.md, SPESIFIKASI, docstring tes | Ganti nama fungsi menjadi `cocokkan_aturan`, sebut metode "Certainty Factor" saja; pencocokan aturan dijelaskan sebagai pengolahan basis pengetahuan |
| K2 | Hasil inferensi belum memiliki `status` success/error; kesalahan dilempar sebagai exception | `inferensi.proses_konsultasi` | Tambah pembungkus yang mengembalikan `{"status": "success", ...}` atau `{"status": "error", "pesan": ...}` |
| K3 | Normal eksklusif: saat ini pilihan yang bertentangan dinonaktifkan, prompt meminta otomatis dilepas | `KonsultasiTab._perbarui_kondisi` | Kembalikan ke perilaku "otomatis tidak dipilih" |
| K4 | Riwayat: `intensitas` disimpan sebagai list, contoh prompt berupa objek `{nilai, cf_user}` | `data_manager.buat_record_riwayat` | Simpan sebagai objek; pembaca riwayat tetap menerima format lama |
| K5 | Treeview Aturan CF belum menampilkan format `IF … THEN … CF_pakar = …` | `AturanPanel` | Tambah kolom "Aturan" dengan format tersebut |
| K6 | Aturan belum punya penanda status validasi yang eksplisit (hanya teks `keterangan`) | `knowledge_base.json`, validasi | Tambah `status_validasi` ("belum divalidasi"/"tervalidasi") dan tampilkan peringatan bila hasil memakai aturan belum tervalidasi |
| K7 | Tidak ada tes GUI di repo (bagian 10E); tes GUI hanya dijalankan di luar repo | `tests/` | Tambah `tests/test_gui.py` yang otomatis dilewati bila tkinter/layar tidak tersedia |
| K8 | Nama hipotesis "Semi-sintetis/Sintetis", prompt memakai "Semi-synthetic/Synthetic" | JSON, tes, GUI | Perlu konfirmasi (lihat bagian 5) |
| K9 | Struktur JSON memakai kunci bahasa Indonesia (`versi`, `faktor`, `spesifikasi_motor` berisi `"MB"`) dan folder `data/`; contoh prompt memakai kunci Inggris dan file di root | JSON, `config.py` | Perlu konfirmasi (lihat bagian 5) |
| K10 | Label tombol "Ubah", prompt menyebut "Edit" | Kelola Pengetahuan | Ganti menjadi "Edit" |
| K11 | README belum memuat cara mengelola basis pengetahuan dan batasan sistem secara lengkap | `README.md` | Lengkapi (Tahap 7) |

Catatan: aturan dengan beberapa kondisi (AND/OR) masih didukung. Ini tidak bertentangan dengan prompt (aturan minimal punya satu evidence), dan basis saat ini hanya memakai aturan satu kondisi.

## 4. Data pakar yang belum tersedia

| Data | Kondisi saat ini |
|---|---|
| CF pakar A01–A04 | Diambil dari ilustrasi BAB 5 laporan, belum dari wawancara mekanik |
| CF pakar A05–A12 | Nilai contoh, belum dari pakar |
| Pasangan evidence → hipotesis (A05–A12) | Contoh, belum diverifikasi pakar |
| `spesifikasi_jaso` tiap jenis oli | Diisi `["MA", "MA2", "MB"]` sebagai contoh (keputusan sebelumnya); master prompt baru melarang menganggap jenis oli otomatis memenuhi JASO tertentu |
| Kekentalan SAE dan interval penggantian | Diisi "Ikuti buku manual kendaraan (belum diisi pakar)" |
| Pemetaan jenis motor → JASO | Sesuai master prompt; tetap tunduk pada buku manual |

## 5. Hal yang perlu dikonfirmasi

1. Nama hipotesis: tetap "Semi-sintetis/Sintetis" atau ganti ke "Semi-synthetic/Synthetic".
2. Struktur JSON: tetap kunci bahasa Indonesia di folder `data/`, atau ikuti contoh prompt (kunci Inggris, file di root).
3. Perlakuan data pakar yang belum tervalidasi (CF pakar dan `spesifikasi_jaso`).

## 6. Rencana implementasi

1. K1, K2: perbaiki penyebutan metode dan format hasil inferensi; perbarui tes.
2. K4, K6: data manager dan basis pengetahuan (status validasi), sesuai keputusan nomor 3.
3. K3, K5, K10: penyesuaian GUI.
4. K7: tes GUI.
5. K8, K9: sesuai keputusan nomor 1 dan 2.
6. K11: README, SPESIFIKASI, CLAUDE.md.
7. Jalankan seluruh tes dan uji GUI, lalu commit bertahap.

## 7. Keputusan dan tindak lanjut

Keputusan pengguna (2026-12-09):
1. Nama hipotesis tetap bahasa Indonesia (Oli Mineral / Semi-sintetis / Sintetis).
2. Struktur JSON tetap (kunci bahasa Indonesia, folder `data/`).
3. Nilai contoh dipertahankan, ditandai `status_validasi: "belum divalidasi"`, dan setiap hasil yang memakainya diberi peringatan.

| No | Status | Perubahan |
|---|---|---|
| K1 | Selesai | `forward_chaining` → `cocokkan_aturan`; metode disebut "Certainty Factor" di config, banner, JSON, docstring, README, CLAUDE.md, SPESIFIKASI |
| K2 | Selesai | `inferensi.jalankan_konsultasi` mengembalikan `status` success/error; GUI memakai pembungkus ini |
| K3 | Selesai | Normal eksklusif kembali ke perilaku "otomatis dilepas" |
| K4 | Selesai | `intensitas` di riwayat berupa objek; `data_manager.daftar_intensitas` membaca format lama dan baru |
| K5 | Selesai | Treeview Aturan CF: kolom `IF … THEN … CF_pakar = …` dan Status |
| K6 | Selesai | `status_validasi` pada aturan dan rekomendasi (validasi, form admin, kolom tabel); peringatan di log, kesimpulan, jendela hasil, detail riwayat |
| K7 | Selesai | `tests/test_gui.py` (6 tes, dilewati tanpa layar) |
| K8 | Tidak diubah | Sesuai keputusan 1 |
| K9 | Tidak diubah | Sesuai keputusan 2 |
| K10 | Selesai | Tombol "Edit", judul form "Tambah / Edit …" |
| K11 | Selesai | README: instalasi, struktur, cara kerja CF, pengelolaan basis, batasan |

Tambahan: kesimpulan kini memuat alasan (evidence pendukung rekomendasi utama); isi jendela hasil dapat digulir agar peringatan tidak memotong bagian Saran.

Hasil uji: 81 tes lulus di Xvfb (Linux). Tanpa layar, 6 tes GUI dilewati. Belum diuji di Windows.
