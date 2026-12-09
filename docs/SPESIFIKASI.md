# Spesifikasi Aplikasi — Sistem Pakar Pemilihan Oli Sepeda Motor

Status: rancangan untuk prototype. Nilai CF pakar dan pasangan faktor–rekomendasi masih contoh dan menunggu validasi mekanik (pakar).

## 1. Basis pengetahuan

### Faktor
| ID | Nama | Kategori | Tipe input |
|---|---|---|---|
| F01 | Bebek | jenis_motor | single (CF_user otomatis 1,0) |
| F02 | Matic | jenis_motor | single (CF_user otomatis 1,0) |
| F03 | Sport | jenis_motor | single (CF_user otomatis 1,0) |
| F04 | Harian | intensitas | single + keyakinan |
| F05 | Jarak jauh | intensitas | single + keyakinan |
| F06 | Balap | intensitas | single + keyakinan |
| F07 | Normal | kondisi_mesin | exclusive + keyakinan |
| F08 | Boros oli | kondisi_mesin | multi + keyakinan |
| F09 | Suara kasar | kondisi_mesin | multi + keyakinan |
| F10 | Cepat panas | kondisi_mesin | multi + keyakinan |

### Rekomendasi (jenis oli)
| ID | Nama |
|---|---|
| R01 | Oli Mineral |
| R02 | Oli Semi-sintetis |
| R03 | Oli Sintetis |

### Spesifikasi ditentukan jenis motor (bukan diranking CF)
| Jenis motor | Spesifikasi |
|---|---|
| Bebek | JASO MA |
| Sport | JASO MA2 |
| Matic | JASO MB |

Output akhir = jenis oli hasil ranking CF + spesifikasi sesuai jenis motor, contoh: "Oli Sintetis JASO MA2 – 92,10%".
Catatan: pemetaan spesifikasi ini usulan awal dan harus dikonfirmasi ke pakar.

### Aturan
Bentuk: IF faktor THEN rekomendasi (CF_pakar 0–1), satu faktor per aturan.
Contoh nilai yang dipakai untuk pengujian (ilustrasi BAB 5 laporan):

| ID | IF | THEN | CF_pakar |
|---|---|---|---|
| A01 | F03 Sport | R02 | 0,6 |
| A02 | F05 Jarak jauh | R02 | 0,4 |
| A03 | F10 Cepat panas | R02 | 0,6 |
| A04 | F03 Sport | R03 | 0,8 |
| A05 | F05 Jarak jauh | R03 | 0,8 |
| A06 | F10 Cepat panas | R03 | 0,6 |

Aturan untuk faktor lain dibuat dengan nilai contoh dan diberi tanda bahwa nilainya belum final.

### Skala keyakinan pengguna (CF_user)
| Pilihan | Nilai |
|---|---|
| Sedikit yakin | 0,4 |
| Cukup yakin | 0,6 |
| Yakin | 0,8 |
| Sangat yakin | 1,0 |

Combobox keyakinan tidak punya nilai bawaan; pengguna wajib memilih.

## 2. Kasus uji wajib (tests/test_inferensi.py)
Input: Sport (CF_user 1,0), Jarak jauh (0,6), Cepat panas (0,4), dengan aturan A01–A06 di atas.
- R03 Sintetis: 0,80 → 0,8960 → 0,92096 → 92,10%
- R02 Semi-sintetis: 0,60 → 0,6960 → 0,76896 → 76,90%
- Ranking: R03 di atas R02. Spesifikasi: JASO MA2.

## 3. Alur mesin inferensi
1. Terima fakta: daftar (id_faktor, cf_user).
2. Forward chaining: cari semua aturan yang faktornya ada di fakta.
3. Hitung CF(H,E) tiap aturan.
4. Kelompokkan per rekomendasi, kombinasikan berurutan.
5. Urutkan dari CF terbesar.
6. Kembalikan juga daftar aturan terpakai dan langkah perhitungan (untuk Log Proses / subsistem penjelasan).

## 4. Antarmuka (Tkinter, jendela 1100×760, ttk.Notebook)
1. Tab Konsultasi: LabelFrame "Faktor Kondisi Motor" (A. jenis motor Radiobutton; B. intensitas Radiobutton + 1 Combobox; C. kondisi mesin Checkbutton + Combobox per kondisi), LabelFrame "Data Customer" (Nama Customer, No. HP, Merek/Tipe Motor; tanggal otomatis), tombol "Jalankan Konsultasi" dan "Reset Form", LabelFrame "Hasil Konsultasi" berisi tk.Text "Log Proses" dan "Kesimpulan".
2. Jendela Hasil (tk.Toplevel 560×680): data customer, ranking + persentase + bar, saran (kekentalan, interval ganti: placeholder dari pakar), tombol "Lihat Riwayat" dan "Tutup".
3. Tab Riwayat Konsultasi: ttk.Treeview (Tanggal, Nama Customer, No. HP, Merek/Tipe, Jenis Motor, Rekomendasi, Keyakinan), tombol "Lihat Detail" dan "Hapus Riwayat". Refresh otomatis setelah konsultasi baru.
4. Tab Info Oli: tk.Text read-only + Scrollbar (jenis oli, spesifikasi JASO, tips perawatan).
5. Tab Kelola Pengetahuan: dibuka lewat simpledialog password admin; Notebook dalam (Faktor | Rekomendasi | Aturan CF), Treeview aturan, form Tambah/Ubah/Hapus.

### Tema warna (gelap hitam + cyan), gunakan ttk.Style dengan tema "clam"
- Latar #0B0F14, panel #111820, input #0D1117, garis #2A3A4C
- Aksen #22D3EE (tab aktif, tombol utama, judul LabelFrame), teks di atas aksen #04131A
- Teks utama #E5E7EB, teks sekunder #9CA3AF, tombol hapus #F87171

## 5. Validasi
| ID | Validasi | Kondisi | Tindakan |
|---|---|---|---|
| V01 | Jenis motor | belum dipilih | messagebox peringatan |
| V02 | Intensitas | belum dipilih | messagebox |
| V03 | Keyakinan intensitas | belum dipilih | messagebox |
| V04 | Kondisi mesin | tidak ada yang dicentang | tombol Jalankan Konsultasi disabled |
| V05 | Normal eksklusif | Normal dicentang | kondisi lain disabled |
| V06 | Gejala dipilih | salah satu gejala dicentang | Normal disabled |
| V07 | Keyakinan kondisi | belum dipilih | messagebox |
| V08 | CF pakar | di luar 0–1 | tolak input |
| V09 | Relasi aturan | ID faktor/rekomendasi tidak ada | tolak perubahan |
| V10 | Nama customer | kosong | messagebox |

## 6. Struktur riwayat_konsultasi.json
Daftar objek: id_konsultasi, tanggal, customer {nama, no_hp, merek_tipe}, input {jenis_motor, intensitas, kondisi_mesin[]}, hasil[] (seluruh ranking: rekomendasi, spesifikasi, cf_akhir, persentase), aturan_terpakai[] (id, cf_pakar, cf_user, cf_hasil), versi_pengetahuan.
Semua angka hasil harus berasal dari mesin inferensi, bukan ditulis manual.

## 7. Struktur basis_pengetahuan.json
Objek dengan kunci:
- `metadata` {judul, metode, versi, keterangan: "nilai contoh", catatan}
- `faktor[]` {id, nama, kategori (jenis_motor | intensitas | kondisi_mesin), tipe_input (single | exclusive | multi)}
- `rekomendasi[]` {id, nama}
- `spesifikasi[]` {id_faktor, jenis_motor, spesifikasi} — pemetaan jenis motor → JASO
- `aturan[]` {id, id_faktor, id_rekomendasi, cf_pakar, keterangan} — A01–A06 = ilustrasi BAB 5; A07 dst. = nilai contoh. Aturan contoh sengaja tidak menyentuh pasangan F03/F05/F10 → R02/R03 agar kasus uji wajib tetap menghasilkan 92,10% dan 76,90% dengan basis lengkap.
- `skala_keyakinan[]` {label, nilai}

## 8. Antarmuka mesin inferensi (inferensi.py)
`jalankan_inferensi(basis, fakta)`; `fakta` = dict {id_faktor: cf_user} atau daftar pasangan. Mengembalikan dict:
`hasil[]` (id_rekomendasi, nama, spesifikasi, cf_akhir, persentase — belum dibulatkan), `spesifikasi`, `aturan_terpakai[]` (id, id_faktor, id_rekomendasi, cf_pakar, cf_user, cf_hasil), `langkah[]` (teks Log Proses).
Fungsi bantu: `hitung_cf_he`, `kombinasi_cf`, `format_persen` (contoh "92,10%"), `format_angka`, `tentukan_spesifikasi`, `validasi_cf`. CF/faktor tidak valid → `ValueError`.
