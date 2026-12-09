# Sistem Pakar Rekomendasi Oli Sepeda Motor

Prototype Tugas Akhir mata kuliah Sistem Berbasis Pengetahuan — Kelompok 3, R7K, Teknik Informatika Universitas Indraprasta PGRI.

Sistem merekomendasikan jenis oli (Mineral, Semi-sintetis, Sintetis) menggunakan forward chaining dan metode **Certainty Factor**:
- jenis motor menentukan spesifikasi JASO (Matic → MB, Bebek/Sport → MA atau MA2);
- intensitas penggunaan dan kondisi mesin menjadi evidence CF untuk meranking jenis oli;
- kandidat yang tidak memenuhi spesifikasi JASO tidak ditampilkan sebagai rekomendasi.

## Teknologi
- Python 3.8+ dengan Tkinter/ttk (GUI desktop), hanya library bawaan
- JSON (basis pengetahuan, riwayat konsultasi, konfigurasi admin)

## Menjalankan
```bash
python main.py
```
Saat tab **Kelola Pengetahuan** dibuka pertama kali, aplikasi meminta pembuatan password admin (disimpan sebagai hash + salt di `data/admin_config.json`).

## Menjalankan tes
```bash
python -m unittest discover -s tests -v
```

## Dokumen
- Spesifikasi: [docs/SPESIFIKASI.md](docs/SPESIFIKASI.md)
- Panduan untuk Claude Code: [CLAUDE.md](CLAUDE.md)

> Nilai CF pakar, metadata `spesifikasi_jaso` tiap jenis oli, serta saran SAE dan interval di `data/knowledge_base.json` masih contoh dan belum diverifikasi pakar. Nilai CF bukan probabilitas atau jaminan kecocokan produk.
