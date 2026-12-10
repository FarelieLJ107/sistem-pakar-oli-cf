# Sistem Pakar Rekomendasi Oli Sepeda Motor (Certainty Factor)

Prototype Tugas Akhir mata kuliah Sistem Berbasis Pengetahuan — Kelompok 3, R7K, Teknik Informatika Universitas Indraprasta PGRI.

Aplikasi desktop yang merekomendasikan jenis oli (Mineral, Semi-sintetis, Sintetis) dengan metode **Certainty Factor (CF)**:
- jenis motor menentukan spesifikasi JASO yang dibutuhkan (Matic → MB, Bebek/Sport → MA atau MA2);
- intensitas penggunaan dan kondisi mesin menjadi evidence CF untuk menilai setiap jenis oli;
- hasil diurutkan dari CF tertinggi, lalu kandidat yang tidak memenuhi spesifikasi JASO dikeluarkan.

## Instalasi
- Python 3.8 atau lebih baru dengan Tkinter (sudah termasuk pada installer Python resmi untuk Windows).
- Tidak ada library tambahan; semua modul berasal dari pustaka bawaan Python.
- Di Linux, bila Tkinter belum ada: `sudo apt-get install python3-tk`.

## Menjalankan
```bash
python main.py
```
File `data/riwayat_konsultasi.json` dibuat otomatis saat pertama kali dijalankan.

## Menjalankan tes
```bash
python -m unittest discover -s tests -v
```
Tes GUI (`tests/test_gui.py`) otomatis dilewati bila tidak ada layar. Di Linux tanpa layar: `xvfb-run -a python -m unittest discover -s tests -v`.

## Struktur folder
```
main.py                  entry point: cek Tkinter, siapkan data, jalankan aplikasi
app_tkinter.py           antarmuka (tab Konsultasi, Riwayat, Info Oli, Kelola Pengetahuan, jendela hasil)
inferensi.py             mesin CF: pencocokan aturan, CF, kombinasi, ranking, filter JASO, penjelasan
data_manager.py          baca/tulis JSON aman, riwayat, versi basis, hash password admin
validasi.py              validasi data customer, form konsultasi, dan basis pengetahuan
config.py                warna, ukuran, skala keyakinan, path file
data/knowledge_base.json basis pengetahuan
data/riwayat_konsultasi.json, data/admin_config.json   dibuat saat aplikasi dipakai (tidak di-commit)
assets/icon.png
tests/                   unittest
docs/SPESIFIKASI.md      spesifikasi lengkap
docs/AUDIT.md            hasil audit terhadap master prompt
```

## Cara kerja Certainty Factor
1. Pengguna memilih jenis motor, satu intensitas penggunaan, dan kondisi mesin beserta tingkat keyakinan (Tidak Yakin 0,2 · Kurang Yakin 0,4 · Cukup Yakin 0,6 · Yakin 0,8 · Sangat Yakin 1,0).
2. Setiap evidence dicocokkan dengan aturan `IF evidence THEN jenis oli` yang memiliki CF pakar.
3. CF(H,E) = CF_user × CF_pakar.
4. Evidence yang mendukung jenis oli yang sama digabung: CFcombine = CF1 + CF2 × (1 − CF1). Jenis oli yang berbeda dihitung terpisah; jenis oli tanpa evidence tidak diberi nilai.
5. Hasil diurutkan dari CF tertinggi, lalu disaring berdasarkan spesifikasi JASO motor.
6. Persentase = CF × 100, dibulatkan dua desimal hanya saat ditampilkan (contoh 60,48%).

Contoh: Sport, Jarak jauh (0,6), Cepat panas (0,4) → Sintetis 60,48%, Semi-sintetis 42,24% (dengan nilai contoh pada basis pengetahuan).

Seluruh langkah perhitungan tampil di Log Proses dan disimpan sebagai snapshot di riwayat, sehingga riwayat lama tidak berubah walaupun basis pengetahuan diperbarui.

## Mengelola basis pengetahuan
1. Buka tab **Kelola Pengetahuan**. Saat pertama kali, aplikasi meminta pembuatan password admin (disimpan sebagai hash PBKDF2 + salt di `data/admin_config.json`, bukan teks asli).
2. Subtab **Faktor**: evidence/kondisi motor dan jenis motor beserta spesifikasi JASO-nya.
3. Subtab **Rekomendasi**: jenis oli, spesifikasi JASO, SAE, interval, dan status validasi.
4. Subtab **Aturan CF**: aturan `IF … THEN … CF_pakar = …`. CF pakar harus 0–1, ID harus unik, faktor dan rekomendasi harus terdaftar, dan jenis motor tidak boleh menjadi kondisi IF.
5. Ubah **Status validasi** menjadi "tervalidasi" hanya setelah nilai dikonfirmasi pakar (mekanik). Setiap penyimpanan divalidasi lalu menaikkan versi basis (1.0 → 1.1 → …).

### Mengganti atau mereset password admin
- **Masih ingat password:** buka tab Kelola Pengetahuan, masukkan password, lalu klik **Ganti Password**.
- **Lupa password (reset):**
  1. Tutup aplikasi.
  2. Hapus file `data/admin_config.json` di folder aplikasi (di Windows lewat File Explorer, atau `del data\admin_config.json` dari Command Prompt di folder aplikasi).
  3. Jalankan lagi `python main.py` dan buka tab **Kelola Pengetahuan**. Aplikasi akan menampilkan "Password admin belum dibuat. Buat password sekarang?"; klik **Yes** lalu buat password baru (minimal 6 karakter, diketik dua kali).
- Reset hanya menghapus password. Basis pengetahuan (`data/knowledge_base.json`) dan riwayat konsultasi (`data/riwayat_konsultasi.json`) tidak berubah.
- Cara yang sama dipakai bila aplikasi melaporkan `admin_config.json` rusak.
- Karena password bisa direset oleh siapa pun yang dapat mengakses folder aplikasi, perlindungan ini hanya di tingkat aplikasi (sesuai untuk prototype desktop satu komputer).

## Batasan sistem
- Nilai CF pakar, pasangan evidence–jenis oli, `spesifikasi_jaso` tiap jenis oli, serta saran SAE dan interval masih **nilai contoh** dan berstatus "belum divalidasi". Aplikasi menampilkan peringatan pada setiap hasil yang memakai data tersebut.
- Nilai CF adalah tingkat keyakinan berdasarkan basis pengetahuan, bukan probabilitas, bukan ukuran kualitas oli, dan bukan jaminan kecocokan produk.
- Spesifikasi JASO ditentukan oleh produk oli, bukan oleh jenis bahan dasarnya. Selalu ikuti buku manual kendaraan dan ketentuan produsen motor.
- Evidence negatif atau saling bertentangan belum didukung karena belum ada rumusan yang divalidasi pakar.
- Validasi nomor HP hanya memeriksa format, bukan apakah nomor aktif.

## Saran pengembangan
Belum diimplementasikan; dicatat untuk pengembangan berikutnya.

**Katalog produk oli sebagai penyaring akhir (tanpa CF).** Saat ini sistem berhenti pada jenis oli (Mineral, Semi-sintetis, Sintetis). Pengembangan berikutnya dapat menambahkan daftar produk oli, sehingga setelah CF menentukan jenis oli, sistem menampilkan contoh produk yang sesuai:
- Data tiap produk: merek, nama produk, jenis bahan dasar, spesifikasi JASO, dan kekentalan SAE, diambil dari kemasan atau situs resmi produsen.
- Produk dipilih bila jenis bahan dasarnya sama dengan hasil CF dan JASO-nya memenuhi kebutuhan motor. Pemeriksaan JASO per produk ini sekaligus menggantikan `spesifikasi_jaso` per jenis oli yang saat ini masih nilai contoh.
- Merek tidak dijadikan hipotesis CF dan tidak diberi skor, karena bobot keyakinan antarmerek sulit divalidasi secara objektif dan dapat terbaca sebagai promosi. Produk ditampilkan urut abjad dengan catatan bahwa daftar tersebut bukan rekomendasi merek dan pengguna tetap mengikuti buku manual kendaraan.
- Perubahan yang dibutuhkan: bagian `produk` di `knowledge_base.json`, subtab Produk di Kelola Pengetahuan, dan bagian contoh produk di jendela hasil. Rumus dan perhitungan CF tidak berubah.

## Dokumen
- Spesifikasi: [docs/SPESIFIKASI.md](docs/SPESIFIKASI.md)
- Audit terhadap master prompt: [docs/AUDIT.md](docs/AUDIT.md)
- Panduan untuk Claude Code: [CLAUDE.md](CLAUDE.md)
