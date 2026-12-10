# Spesifikasi Aplikasi — Sistem Pakar Rekomendasi Oli Sepeda Motor (Certainty Factor)

Status: prototype. Nilai CF pakar, pasangan faktor–rekomendasi, metadata `spesifikasi_jaso` tiap jenis oli, serta saran SAE dan interval masih **contoh** dan menunggu validasi mekanik (pakar).

Catatan metodologi: sistem adalah alat bantu rekomendasi berbasis pengetahuan. Nilai CF bukan probabilitas ilmiah, jaminan kualitas oli, atau jaminan bahwa produk tertentu pasti cocok.

## 1. Pemisahan peran (wajib dipertahankan)
| Komponen | Peran |
|---|---|
| Jenis motor | Menentukan spesifikasi JASO yang dibutuhkan (CF user otomatis 1,0). **Bukan** evidence CF. |
| Intensitas penggunaan + kondisi mesin | Evidence untuk hipotesis jenis oli. |
| Certainty Factor | Peringkat hipotesis H1 Oli Mineral, H2 Oli Semi-sintetis, H3 Oli Sintetis. |
| Filter spesifikasi | Kandidat hanya layak bila metadata `spesifikasi_jaso`-nya memuat minimal satu kode JASO yang dibutuhkan motor. |

Aturan seperti `Matic + Harian → Oli Mineral` dilarang; validasi menolak aturan yang kondisinya memuat faktor jenis motor.

## 2. Basis pengetahuan (`data/knowledge_base.json`, versi awal 1.0)

### Faktor
| ID | Nama | Kategori | Tipe input |
|---|---|---|---|
| F01 | Bebek | jenis_motor | single |
| F02 | Matic | jenis_motor | single |
| F03 | Sport | jenis_motor | single |
| F04 | Harian | intensitas | single |
| F05 | Jarak jauh | intensitas | single |
| F06 | Balap | intensitas | single |
| F07 | Normal | kondisi_mesin | exclusive |
| F08 | Boros oli | kondisi_mesin | multi |
| F09 | Suara kasar | kondisi_mesin | multi |
| F10 | Cepat panas | kondisi_mesin | multi |

### Spesifikasi motor (aturan awal; tetap ikuti rekomendasi pabrikan)
| Jenis motor | Spesifikasi |
|---|---|
| Matic | JASO MB |
| Bebek | JASO MA atau MA2 |
| Sport | JASO MA atau MA2 |

### Rekomendasi
| ID | Jenis oli | spesifikasi_jaso | SAE / interval |
|---|---|---|---|
| R01 | Oli Mineral | MA, MA2, MB | Ikuti buku manual kendaraan (belum diisi pakar) |
| R02 | Oli Semi-sintetis | MA, MA2, MB | idem |
| R03 | Oli Sintetis | MA, MA2, MB | idem |

`spesifikasi_jaso` = nilai contoh, belum diverifikasi pakar. Jenis bahan dasar oli tidak menentukan JASO; JASO ditentukan oleh produk. Dengan data contoh ini filter tetap dijalankan dan dicatat di log, tetapi tidak ada kandidat yang tereliminasi. Admin dapat mengubahnya lewat tab Kelola Pengetahuan.

### Aturan (satu kondisi per aturan; semua nilai contoh)
| ID | IF | THEN | CF pakar | Keterangan |
|---|---|---|---|---|
| A01 | Jarak jauh | Semi-sintetis | 0,4 | ilustrasi BAB 5 |
| A02 | Cepat panas | Semi-sintetis | 0,6 | ilustrasi BAB 5 |
| A03 | Jarak jauh | Sintetis | 0,8 | ilustrasi BAB 5 |
| A04 | Cepat panas | Sintetis | 0,6 | ilustrasi BAB 5 |
| A05 | Harian | Mineral | 0,6 | nilai contoh |
| A06 | Harian | Semi-sintetis | 0,4 | nilai contoh |
| A07 | Balap | Sintetis | 0,8 (Yakin) | nilai contoh |
| A08 | Normal | Mineral | 0,4 | nilai contoh |
| A09 | Normal | Semi-sintetis | 0,4 | nilai contoh |
| A10 | Boros oli | Mineral | 0,6 | nilai contoh |
| A11 | Suara kasar | Semi-sintetis | 0,6 | nilai contoh |
| A12 | Suara kasar | Sintetis | 0,4 | nilai contoh |

Aturan lama yang memakai jenis motor sebagai evidence (Sport→Semi-sintetis/Sintetis, Bebek/Matic→Mineral/Semi-sintetis) sudah dihapus.

### Skala keyakinan pengguna (CF user) — `config.SKALA_KEYAKINAN`
| Pilihan | Nilai |
|---|---|
| Tidak Yakin | 0,2 |
| Kurang Yakin | 0,4 |
| Cukup Yakin | 0,6 |
| Yakin | 0,8 |
| Sangat Yakin | 1,0 |

CF pakar memakai skala yang sama: jawaban mekanik ("Yakin", "Sangat Yakin", …) dikonversi ke nilai di atas. Form Aturan CF menyediakan pilihan skala ini (mis. "Yakin (0,8)") dan tetap menerima angka 0–1 untuk nilai di luar skala.

Combobox keyakinan tidak punya nilai bawaan; pengguna wajib memilih. Kondisi Normal juga memiliki Combobox keyakinan karena memiliki aturan sendiri.

### Struktur JSON
- `versi` (teks, naik otomatis setiap perubahan admin: 1.0 → 1.1 → …), `metadata` {judul, metode, keterangan: "nilai contoh", catatan}
- `faktor[]` {id, nama, kategori, tipe_input}
- `spesifikasi_motor[]` {id_faktor, spesifikasi_jaso[], keterangan}
- `rekomendasi[]` {id, jenis_oli, spesifikasi_jaso[], kekentalan_sae, interval_penggantian, informasi, keterangan, status_validasi}
- `aturan[]` {id, kondisi[] (id faktor), operator ("AND" | "OR"), then (id rekomendasi), cf_pakar (0–1), keterangan (sumber), status_validasi}
- `status_validasi` ∈ {"belum divalidasi", "tervalidasi"}; bila tidak ada dianggap "belum divalidasi". Semua data awal "belum divalidasi". Status tidak mengubah nilai CF, tetapi setiap hasil yang memakai data belum tervalidasi diberi peringatan (log, kesimpulan, jendela hasil, riwayat).

## 3. Mesin Certainty Factor (`inferensi.py`)
Metode sistem pakar hanya Certainty Factor. Pencocokan fakta dengan aturan adalah mekanisme pengolahan basis pengetahuan untuk mengambil CF pakar, bukan metode inferensi tambahan (Forward/Backward Chaining tidak diklaim).

Urutan:
1. Terima fakta (jenis motor + evidence `{id_faktor: cf_user}`) yang sudah divalidasi.
2. Jenis motor → spesifikasi JASO (`tentukan_spesifikasi`).
3. Cocokkan evidence dengan aturan (`cocokkan_aturan`):
   - satu kondisi / AND: aktif bila semua kondisi ada; CF(E) = minimum CF user.
   - OR: aktif bila minimal satu kondisi ada; CF(E) = maksimum CF user kondisi yang ada.
4. `hitung_cf_aturan`: CF(H,E) = CF(E) × CF(Rule).
5. `kombinasikan_per_hipotesis`: CFcombine = CF1 + CF2 × (1 − CF1), berurutan sesuai urutan aturan, hanya untuk hipotesis yang sama. Setiap aturan dipakai sekali; aturan ganda (kondisi, operator, THEN sama) ditolak validasi.
6. `ranking_rekomendasi`: urut CF terbesar (seri → urutan rekomendasi di basis).
7. `filter_spesifikasi`: pisahkan kandidat layak dan tereliminasi beserta alasannya.
8. Hipotesis tanpa aturan cocok tidak diberi CF (dicatat "evidence belum cukup"). Jika tidak ada kandidat layak, kesimpulan menyarankan buku manual/teknisi.
9. `buat_kesimpulan` dan `buat_log_proses` (7 bagian: fakta, spesifikasi, aturan cocok, perhitungan CF, kombinasi CF, filter & ranking, kesimpulan) dari data aktual.

CF negatif dan penyelesaian konflik evidence belum didefinisikan sehingga ditolak (CF pakar dan CF user wajib 0–1). Pembulatan hanya di tampilan (`format_persen`, 2 desimal dengan koma).

`proses_konsultasi(basis, id_jenis_motor, evidence)` mengembalikan dict: `versi_pengetahuan`, `fakta`, `spesifikasi`, `aturan_cocok`, `kombinasi`, `kandidat`, `peringkat`, `tereliminasi`, `tanpa_evidence`, `peringatan_validasi`, `kesimpulan` (rekomendasi utama, CF, alasan berupa evidence pendukung, JASO), `log_proses`; kesalahan dilempar sebagai `ValueError`.

`jalankan_konsultasi(...)` (dipakai GUI) membungkusnya: `{"status": "success", ...}` atau `{"status": "error", "pesan": "..."}` tanpa exception.

## 4. Kasus uji wajib (`tests/test_inferensi.py`)
Input: Sport (spesifikasi), Jarak jauh (0,6), Cepat panas (0,4).
- Sintetis: A03 0,6 × 0,8 = 0,48; A04 0,4 × 0,6 = 0,24; 0,48 + 0,24 × (1 − 0,48) = **0,6048 → 60,48%**
- Semi-sintetis: A01 0,24; A02 0,24; 0,24 + 0,24 × (1 − 0,24) = **0,4224 → 42,24%**
- Mineral: tidak ada aturan cocok → tidak diberi CF.
- Ranking: Sintetis, Semi-sintetis. Spesifikasi: JASO MA atau JASO MA2. Tidak ada yang tereliminasi.

Cakupan tes lain: kombinasi tiga evidence (R02 = 0,699648), Bebek → MA/MA2, Matic → MB, filter JASO, tidak ada kandidat layak, evidence tanpa aturan, AND/OR, format `status` success/error, peringatan data belum tervalidasi, validasi basis, JSON kosong/rusak, snapshot riwayat, password. `tests/test_gui.py` menguji navigasi, reset, validasi form, Normal eksklusif, jendela hasil, pembaruan riwayat, login admin, dan CRUD aturan; dilewati otomatis bila tidak ada layar (`xvfb-run -a python -m unittest discover -s tests`).

Catatan: angka 92,10% / 76,90% pada draf BAB 5 lama berasal dari aturan Sport→oli yang sekarang dilarang; laporan perlu disesuaikan.

## 5. Antarmuka (`app_tkinter.py`, jendela 1100×760, ttk.Notebook, tema clam)
Tata letak mengikuti dokumen rancangan UI (Rancangan_UI_Sistem_Pakar_Oli_Motor.html): setiap tab diawali banner judul, isi dikelompokkan dalam kotak berbingkai cyan dengan judul cyan (helper `buat_kotak`), tab aktif berwarna cyan. Angka pada mockup rancangan hanya ilustrasi; nilai yang tampil berasal dari mesin inferensi.

1. **Konsultasi** — banner; kotak "Faktor Kondisi Motor" (A. jenis motor Radiobutton, CF 1,0; B. intensitas Radiobutton + 1 Combobox keyakinan; C. kondisi mesin Checkbutton dua kolom, Combobox muncul hanya saat dicentang). Normal eksklusif: bila Normal dicentang, kondisi abnormal otomatis dilepas; bila kondisi abnormal dicentang, Normal otomatis dilepas. Pilihan Combobox ditampilkan sebagai "Cukup Yakin (0,6)". Kotak "Data Customer" (label di atas isian: Nama, No. HP, Merek/Tipe; tanggal otomatis dari jam komputer); tombol "Jalankan Konsultasi" dan "Reset Form"; kotak "Hasil Konsultasi" (Log Proses + Kesimpulan, read-only).
2. **Jendela Hasil** (Toplevel 560×680) — header cyan "HASIL KONSULTASI"; kotak Data Customer; kotak Rekomendasi Oli (peringkat 1 cyan tebal dengan Progressbar cyan, peringkat lain abu-abu, kandidat tidak layak beserta alasan, peringatan data belum tervalidasi, catatan bahwa CF bukan probabilitas; isi dapat digulir); kotak Saran (JASO, SAE, interval, dasar penalaran, tips); tombol "Lihat Riwayat" dan "Tutup".
3. **Riwayat Konsultasi** — Treeview (Tanggal, Nama Customer, No. HP, Merek/Tipe, Jenis Motor, Rekomendasi + JASO, Keyakinan rata kanan), terbaru di atas, teks kosong bila belum ada data, "Lihat Detail" (snapshot lengkap + log), "Hapus Riwayat" (konfirmasi, hanya record terpilih), "Total: N konsultasi".
4. **Info Oli** — jenis oli, JASO MA/MA1/MA2/MB, SAE J300, tips perawatan, catatan CF.
5. **Kelola Pengetahuan** — terkunci (tampilan tengah dengan tombol "Buka Akses Admin"); password diminta saat tab dibuka (pertama kali: buat password). Subtab Faktor | Rekomendasi | Aturan CF: daftar di kiri, form "Tambah / Edit" di kanan dengan Tambah/Edit/Hapus/Bersihkan Form; Treeview Aturan CF berformat `IF [evidence] THEN [hipotesis] CF_pakar = [nilai]` + kolom Status; form aturan dan rekomendasi memiliki pilihan status validasi; tombol Ganti Password dan Kunci Halaman di kanan atas. Setiap operasi memeriksa `App.pastikan_admin()`, menerapkan perubahan pada salinan basis, memvalidasi seluruh basis, lalu menyimpan dan menaikkan versi.

Warna utama: BG #0B0F14, PANEL #111820, INPUT #0D1117, CYAN #22D3EE, TEXT #E5E7EB, MUTED #9CA3AF, DANGER #F87171, DARK_TEXT #04131A, garis #2A3A4C; warna tambahan rancangan (banner #0E2A33, bingkai #0E7490, tab #1A2430, seleksi #0E3440, dll.) — semua di `config.py`.

## 6. Validasi (`validasi.py`)
| ID | Validasi | Aturan |
|---|---|---|
| V01 | Nama Customer | wajib, ≥ 2 karakter setelah trim, harus mengandung huruf; hanya huruf, spasi, titik, apostrof, tanda hubung |
| V02 | No. HP | wajib; format 08…, 628…, +628… (spasi/tanda hubung pemisah diabaikan); 10–13 digit dalam format 08; dinormalisasi ke 08…; hanya cek format, bukan status aktif |
| V03 | Merek/Tipe Motor | wajib, tidak boleh hanya spasi, disimpan setelah trim |
| V04 | Jenis motor | wajib dipilih |
| V05 | Intensitas + keyakinan | wajib dipilih |
| V06 | Kondisi mesin | minimal satu; setiap kondisi wajib punya keyakinan |
| V07 | Normal eksklusif | Normal tidak boleh bersama kondisi lain (UI otomatis melepas pilihan yang bertentangan, validasi tetap memeriksa) |
| V08 | CF pakar | label skala keyakinan (mis. "Yakin" atau "Yakin (0,8)") atau angka 0–1 (koma atau titik); label dan angka yang tidak cocok ditolak; `status_validasi` hanya "belum divalidasi" atau "tervalidasi" |
| V09 | Relasi aturan | IF hanya faktor intensitas/kondisi yang ada; THEN rekomendasi yang ada; ID unik; tidak ada aturan ganda; AND yang mustahil terpenuhi ditolak (dua intensitas, atau Normal + kondisi lain) |
| V10 | Faktor/rekomendasi | ID unik; jenis motor wajib punya JASO; kode JASO ∈ {MA, MA1, MA2, MB}; faktor/rekomendasi yang masih dipakai aturan tidak boleh dihapus |

## 7. Penyimpanan (`data_manager.py`)
- UTF-8, penulisan atomik (file sementara + `os.replace`).
- File riwayat belum ada → dibuat `{"riwayat": []}`. JSON rusak/struktur salah → `DataError`, file tidak ditimpa.
- `riwayat_konsultasi.json`: `{"riwayat": [record]}`; record = `id` (KNS-YYYYMMDD-NNN), `tanggal`, `customer` {nama, no_hp, merek_tipe_motor}, `input` {jenis_motor, id_jenis_motor, cf_jenis_motor, intensitas {id, nilai, cf_user}, kondisi_mesin[] ({id, nilai, cf_user})}, `hasil` {spesifikasi, peringkat[], tereliminasi[], tanpa_evidence[], saran, peringatan_validasi[]}, `penjelasan` {aturan_cocok[], log_proses, kesimpulan}, `versi_pengetahuan`. Riwayat adalah snapshot dan tidak dihitung ulang. Record lama dengan `intensitas` berupa list tetap dapat dibaca (`daftar_intensitas`).
- `admin_config.json`: `{"password": {algoritma: "pbkdf2_sha256", iterasi, salt, hash}}` (salt acak 16 byte, 200.000 iterasi).
- `riwayat_konsultasi.json` dan `admin_config.json` tidak dimasukkan ke git (berisi data customer/hash).

## 8. Saran pengembangan (belum diimplementasikan)
- **Katalog produk oli sebagai penyaring akhir, tanpa CF.** Alur: CF menentukan jenis oli → filter JASO → tampilkan contoh produk yang jenis bahan dasarnya sama dan JASO-nya memenuhi kebutuhan motor.
  - Usulan struktur: `produk[]` {id, merek, nama_produk, id_rekomendasi (jenis bahan dasar), spesifikasi_jaso[], kekentalan_sae, sumber (kemasan/situs resmi), tanggal_cek}.
  - Merek bukan hipotesis CF dan tidak diberi skor; produk diurutkan abjad dan diberi catatan "bukan rekomendasi merek; ikuti buku manual kendaraan".
  - Dengan JASO diperiksa per produk, `spesifikasi_jaso` per jenis oli tidak lagi diperlukan sebagai nilai contoh.
  - Rumus CF, kasus uji wajib, dan riwayat lama tidak berubah; riwayat baru dapat menyimpan snapshot produk yang ditampilkan.
