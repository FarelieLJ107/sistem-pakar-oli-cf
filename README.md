# Sistem Pakar Pemilihan Oli Sepeda Motor

Prototype Tugas Akhir mata kuliah Sistem Berbasis Pengetahuan — Kelompok 3, R7K, Teknik Informatika Universitas Indraprasta PGRI.

Sistem merekomendasikan jenis oli berdasarkan jenis motor, intensitas penggunaan, dan kondisi mesin menggunakan forward chaining dan metode **Certainty Factor**.

## Teknologi
- Python 3 + Tkinter (GUI desktop)
- JSON (basis pengetahuan dan riwayat konsultasi)

## Menjalankan
```bash
python app_tkinter.py
```

## Menjalankan tes
```bash
python -m unittest discover -s tests -v
```

## Dokumen
- Spesifikasi: [docs/SPESIFIKASI.md](docs/SPESIFIKASI.md)
- Panduan untuk Claude Code: [CLAUDE.md](CLAUDE.md)

> Nilai CF pakar di `data/basis_pengetahuan.json` masih contoh dan akan diganti dengan hasil wawancara mekanik.
