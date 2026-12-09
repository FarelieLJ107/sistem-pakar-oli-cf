"""Mesin inferensi Sistem Pakar Rekomendasi Oli Sepeda Motor.

Metode sistem pakar: Certainty Factor (CF) saja. Pencocokan fakta dengan
aturan IF-THEN (``cocokkan_aturan``) hanyalah mekanisme pengolahan basis
pengetahuan untuk mengambil CF pakar, bukan metode inferensi tambahan.

Pemisahan peran (jangan dicampur):
- Jenis motor          -> spesifikasi JASO yang dibutuhkan (bukan evidence CF).
- Intensitas & kondisi -> evidence untuk hipotesis jenis oli.
- CF                   -> peringkat hipotesis jenis oli.
- Filter spesifikasi   -> kelayakan kandidat akhir.

Rumus:
    CF(H,E)       = CF(E) x CF(Rule)            (CF user x CF pakar)
    CF_kombinasi  = CF1 + CF2 x (1 - CF1)       (hanya untuk hipotesis yang sama,
                                                 diulang berurutan sesuai urutan aturan)
    Persentase    = CF akhir x 100

Premis majemuk pada satu aturan:
    AND -> CF(E) = nilai minimum CF user dari semua kondisi (aturan aktif bila
           semua kondisi ada pada fakta).
    OR  -> CF(E) = nilai maksimum CF user dari kondisi yang ada pada fakta
           (aturan aktif bila minimal satu kondisi ada pada fakta).

Basis pengetahuan saat ini hanya memuat CF positif (0-1); CF negatif dan
konflik evidence belum didefinisikan sehingga ditolak oleh validasi.

Pembulatan hanya dilakukan di tahap tampilan (``format_persen``,
``format_angka``), tidak di tengah perhitungan. Modul ini tidak mengimpor
tkinter.
"""

import config
import validasi

TIPS_UMUM = (
    "Ikuti spesifikasi JASO, kekentalan SAE, dan interval penggantian pada buku manual kendaraan.",
    "Periksa level oli secara berkala sesuai prosedur buku manual.",
    "Bila mesin boros oli, bersuara kasar, atau cepat panas, periksakan ke teknisi; "
    "penggantian oli tidak menggantikan perbaikan mekanis.",
)


# ---------------------------------------------------------------------------
# Format tampilan
# ---------------------------------------------------------------------------
def format_persen(cf):
    """Ubah CF (0-1) menjadi teks persentase 2 desimal dengan koma, mis. '92,10%'."""
    return f"{cf * 100:.2f}".replace(".", ",") + "%"


def format_angka(nilai):
    """Tampilkan angka tanpa nol berlebih dengan koma desimal, mis. 0.896 -> '0,896', 1 -> '1,0'."""
    teks = f"{nilai:.6g}"
    if "." not in teks and "e" not in teks:
        teks += ".0"
    return teks.replace(".", ",")


def format_jaso(daftar_kode):
    """['MA', 'MA2'] -> 'JASO MA atau JASO MA2'."""
    if not daftar_kode:
        return "-"
    return " atau ".join(f"JASO {k}" for k in daftar_kode)


# ---------------------------------------------------------------------------
# Rumus dasar CF
# ---------------------------------------------------------------------------
def validasi_cf(nilai, nama="CF"):
    """Pastikan nilai CF berupa angka dalam rentang 0-1; kembalikan sebagai float."""
    if isinstance(nilai, bool) or not isinstance(nilai, (int, float)):
        raise ValueError(f"{nama} harus berupa angka, bukan {nilai!r}.")
    if not 0.0 <= nilai <= 1.0:
        raise ValueError(f"{nama} harus berada di rentang 0 sampai 1, bukan {nilai}.")
    return float(nilai)


def hitung_cf_aturan(cf_pakar, cf_user):
    """CF(H,E) = CF(E) x CF(Rule) = CF user x CF pakar."""
    return validasi_cf(cf_user, "CF user") * validasi_cf(cf_pakar, "CF pakar")


def kombinasi_cf(cf1, cf2):
    """Kombinasikan dua CF positif untuk hipotesis yang sama: CF1 + CF2 x (1 - CF1)."""
    cf1 = validasi_cf(cf1, "CF1")
    cf2 = validasi_cf(cf2, "CF2")
    return cf1 + cf2 * (1 - cf1)


# ---------------------------------------------------------------------------
# Akses basis pengetahuan
# ---------------------------------------------------------------------------
def load_knowledge_base(path=None):
    """Muat basis pengetahuan tervalidasi (diteruskan ke data_manager)."""
    import data_manager  # impor lokal: data_manager juga bebas tkinter

    return data_manager.load_knowledge_base(path)


def _indeks(daftar):
    return {item["id"]: item for item in daftar}


def tentukan_spesifikasi(basis, id_jenis_motor):
    """Kembalikan daftar kode JASO yang dibutuhkan jenis motor, mis. ['MB']."""
    for item in basis["spesifikasi_motor"]:
        if item["id_faktor"] == id_jenis_motor:
            return list(item["spesifikasi_jaso"])
    raise ValueError(f"Spesifikasi JASO untuk jenis motor {id_jenis_motor} tidak ditemukan.")


def teks_kondisi(basis, aturan):
    """Teks premis IF, mis. 'Jarak jauh AND Cepat panas'."""
    faktor = _indeks(basis["faktor"])
    nama = [faktor[f]["nama"] if f in faktor else f for f in aturan["kondisi"]]
    return f" {aturan['operator']} ".join(nama) if len(nama) > 1 else nama[0]


# ---------------------------------------------------------------------------
# Tahapan inferensi
# ---------------------------------------------------------------------------
def cocokkan_aturan(basis, evidence):
    """Cocokkan evidence pengguna dengan aturan IF-THEN pada basis pengetahuan.

    ``evidence`` = dict {id_faktor: cf_user} (tanpa jenis motor).
    Mengembalikan daftar aturan yang cocok (urut sesuai basis) beserta
    CF(E), CF pakar, dan CF(H,E).
    """
    faktor = _indeks(basis["faktor"])
    rekomendasi = _indeks(basis["rekomendasi"])
    cocok = []
    for aturan in basis["aturan"]:
        kondisi = aturan["kondisi"]
        ada = [f for f in kondisi if f in evidence]
        if aturan["operator"] == "AND" or len(kondisi) == 1:
            if len(ada) != len(kondisi):
                continue
            cf_e = min(evidence[f] for f in kondisi)
        else:  # OR
            if not ada:
                continue
            cf_e = max(evidence[f] for f in ada)
        cf_hasil = hitung_cf_aturan(aturan["cf_pakar"], cf_e)
        cocok.append({
            "id": aturan["id"],
            "kondisi": list(kondisi),
            "kondisi_terpenuhi": ada,
            "operator": aturan["operator"],
            "if_teks": teks_kondisi(basis, aturan),
            "then": aturan["then"],
            "then_teks": rekomendasi[aturan["then"]]["jenis_oli"],
            "cf_user_kondisi": {f: evidence[f] for f in ada},
            "nama_kondisi": {f: faktor[f]["nama"] for f in ada},
            "cf_user": cf_e,
            "cf_pakar": aturan["cf_pakar"],
            "cf_hasil": cf_hasil,
            "status_validasi": validasi.status_validasi(aturan),
        })
    return cocok


def kombinasikan_per_hipotesis(aturan_cocok):
    """Kelompokkan CF(H,E) per hipotesis lalu kombinasikan berurutan.

    Mengembalikan (cf_akhir {id_rek: cf}, langkah {id_rek: [langkah...]}).
    Setiap aturan hanya dipakai sekali; CF hipotesis berbeda tidak digabung.
    """
    cf_akhir = {}
    langkah = {}
    for item in aturan_cocok:
        id_rek = item["then"]
        if id_rek not in cf_akhir:
            cf_akhir[id_rek] = item["cf_hasil"]
            langkah[id_rek] = [{
                "aturan": item["id"], "cf_sebelum": None,
                "cf_evidence": item["cf_hasil"], "cf_sesudah": item["cf_hasil"],
            }]
        else:
            sebelum = cf_akhir[id_rek]
            sesudah = kombinasi_cf(sebelum, item["cf_hasil"])
            cf_akhir[id_rek] = sesudah
            langkah[id_rek].append({
                "aturan": item["id"], "cf_sebelum": sebelum,
                "cf_evidence": item["cf_hasil"], "cf_sesudah": sesudah,
            })
    return cf_akhir, langkah


def ranking_rekomendasi(basis, cf_akhir):
    """Urutkan hipotesis dari CF terbesar (seri: urutan rekomendasi di basis)."""
    urutan = {r["id"]: i for i, r in enumerate(basis["rekomendasi"])}
    rekomendasi = _indeks(basis["rekomendasi"])
    hasil = [
        {
            "id_rekomendasi": id_rek,
            "jenis_oli": rekomendasi[id_rek]["jenis_oli"],
            "cf_akhir": cf,
            "persentase": cf * 100,
        }
        for id_rek, cf in cf_akhir.items()
    ]
    hasil.sort(key=lambda h: (-h["cf_akhir"], urutan[h["id_rekomendasi"]]))
    return hasil


def filter_spesifikasi(basis, kandidat, spek_dibutuhkan):
    """Pisahkan kandidat yang memenuhi spesifikasi JASO dari yang tidak.

    Kandidat layak jika metadata ``spesifikasi_jaso`` rekomendasinya memuat
    minimal satu kode JASO yang dibutuhkan motor.
    Mengembalikan (layak, tereliminasi); urutan ranking dipertahankan.
    """
    rekomendasi = _indeks(basis["rekomendasi"])
    layak, tereliminasi = [], []
    for item in kandidat:
        rek = rekomendasi[item["id_rekomendasi"]]
        cocok = [k for k in spek_dibutuhkan if k in rek["spesifikasi_jaso"]]
        if cocok:
            layak.append({
                **item,
                "spesifikasi_cocok": cocok,
                "saran": {
                    "spesifikasi_jaso": format_jaso(cocok),
                    "kekentalan_sae": rek.get("kekentalan_sae", ""),
                    "interval_penggantian": rek.get("interval_penggantian", ""),
                    "informasi": rek.get("informasi", ""),
                    "tips": list(TIPS_UMUM),
                },
                "status_spesifikasi": validasi.status_validasi(rek),
            })
        else:
            tereliminasi.append({
                **item,
                "spesifikasi_kandidat": list(rek["spesifikasi_jaso"]),
                "alasan": (
                    f"Metadata {rek['jenis_oli']} ({format_jaso(rek['spesifikasi_jaso'])}) "
                    f"tidak memenuhi kebutuhan {format_jaso(spek_dibutuhkan)}."
                ),
            })
    for nomor, item in enumerate(layak, start=1):
        item["peringkat"] = nomor
    return layak, tereliminasi


# ---------------------------------------------------------------------------
# Subsistem penjelasan
# ---------------------------------------------------------------------------
def buat_log_proses(proses):
    """Susun Log Proses 7 bagian dari data aktual hasil inferensi."""
    a = format_angka
    baris = []
    fakta = proses["fakta"]
    motor = fakta["jenis_motor"]

    baris.append("[1] FAKTA YANG DIKETAHUI")
    baris.append(f"- Jenis motor : {motor['nama']} (CF user = {a(motor['cf_user'])}, "
                 "hanya untuk spesifikasi)")
    for e in fakta["evidence"]:
        label = config.LABEL_KATEGORI.get(e["kategori"], e["kategori"])
        baris.append(f"- {label} : {e['nama']} (CF user = {a(e['cf_user'])})")

    baris.append("")
    baris.append("[2] SPESIFIKASI MOTOR")
    baris.append(f"- Jenis motor terdeteksi : {motor['nama']}")
    baris.append(f"- Spesifikasi dibutuhkan : {proses['spesifikasi']['teks']}")

    baris.append("")
    baris.append("[3] ATURAN YANG COCOK")
    if not proses["aturan_cocok"]:
        baris.append("- Tidak ada aturan yang cocok dengan fakta.")
    for r in proses["aturan_cocok"]:
        tanda = "" if r["status_validasi"] == config.STATUS_TERVALIDASI else " [belum divalidasi]"
        baris.append(f"- {r['id']}: IF {r['if_teks']} THEN {r['then_teks']} "
                     f"(CF pakar = {a(r['cf_pakar'])}){tanda}")

    baris.append("")
    baris.append("[4] PERHITUNGAN CF")
    baris.append("Rumus: CF(H,E) = CF(E) x CF(Rule)")
    for r in proses["aturan_cocok"]:
        if len(r["kondisi"]) > 1:
            rincian = ", ".join(
                f"{r['nama_kondisi'][f]}={a(cf)}" for f, cf in r["cf_user_kondisi"].items()
            )
            fungsi = "min" if r["operator"] == "AND" else "max"
            baris.append(f"- {r['id']}: CF(E) = {fungsi}({rincian}) = {a(r['cf_user'])}")
        baris.append(f"- {r['id']}: CF(H,E) = {a(r['cf_user'])} x {a(r['cf_pakar'])} "
                     f"= {a(r['cf_hasil'])} -> {r['then_teks']}")
    if not proses["aturan_cocok"]:
        baris.append("- Tidak ada perhitungan.")

    baris.append("")
    baris.append("[5] KOMBINASI CF")
    baris.append("Rumus: CFcombine = CF1 + CF2 x (1 - CF1)")
    nama_rek = {r["id"]: r["jenis_oli"] for r in proses["rekomendasi_basis"]}
    if not proses["kombinasi"]:
        baris.append("- Tidak ada hipotesis yang didukung evidence.")
    for id_rek, langkah in proses["kombinasi"].items():
        evidence = ", ".join(l["aturan"] for l in langkah)
        baris.append(f"- {nama_rek[id_rek]} (evidence: {evidence})")
        for l in langkah:
            if l["cf_sebelum"] is None:
                baris.append(f"    CF awal ({l['aturan']}) = {a(l['cf_evidence'])}")
            else:
                baris.append(
                    f"    {a(l['cf_sebelum'])} + {a(l['cf_evidence'])} x (1 - {a(l['cf_sebelum'])}) "
                    f"= {a(l['cf_sesudah'])} ({l['aturan']})"
                )
        baris.append(f"    CF akhir = {a(langkah[-1]['cf_sesudah'])} "
                     f"({format_persen(langkah[-1]['cf_sesudah'])})")
    for nama in proses["tanpa_evidence"]:
        baris.append(f"- {nama}: tidak ada aturan yang cocok, evidence belum cukup "
                     "(tidak diberi nilai CF).")

    baris.append("")
    baris.append("[6] FILTER DAN RANKING")
    baris.append(f"Spesifikasi dibutuhkan: {proses['spesifikasi']['teks']}")
    if proses["peringkat"]:
        baris.append("Kandidat memenuhi spesifikasi:")
        for p in proses["peringkat"]:
            baris.append(f"  {p['peringkat']}. {p['jenis_oli']} - CF {a(p['cf_akhir'])} "
                         f"({format_persen(p['cf_akhir'])}) - {p['saran']['spesifikasi_jaso']}")
    else:
        baris.append("Kandidat memenuhi spesifikasi: tidak ada.")
    if proses["tereliminasi"]:
        baris.append("Kandidat tidak memenuhi spesifikasi:")
        for t in proses["tereliminasi"]:
            baris.append(f"  - {t['jenis_oli']} (CF {a(t['cf_akhir'])}): {t['alasan']}")
    else:
        baris.append("Kandidat tidak memenuhi spesifikasi: tidak ada yang tereliminasi.")

    baris.append("")
    baris.append("[7] KESIMPULAN")
    baris.extend(proses["kesimpulan"].splitlines())
    return "\n".join(baris)


def buat_kesimpulan(proses):
    """Susun teks kesimpulan dari hasil peringkat."""
    if not proses["peringkat"]:
        return (
            "Sistem belum dapat memberikan rekomendasi karena evidence belum cukup atau "
            "tidak ada kandidat yang memenuhi spesifikasi.\n"
            "Silakan periksa buku manual kendaraan atau konsultasikan dengan teknisi."
        )
    utama = proses["peringkat"][0]
    saran = utama["saran"]
    baris = [
        f"Rekomendasi utama : {utama['jenis_oli']}",
        f"Keyakinan (CF)    : {format_persen(utama['cf_akhir'])} (CF {format_angka(utama['cf_akhir'])})",
        f"Spesifikasi       : {saran['spesifikasi_jaso']}",
        f"Kekentalan (SAE)  : {saran['kekentalan_sae'] or '-'}",
        f"Interval ganti    : {saran['interval_penggantian'] or '-'}",
    ]
    if saran["informasi"]:
        baris.append(f"Penjelasan        : {saran['informasi']}")
    alasan = [r for r in proses["aturan_cocok"] if r["then"] == utama["id_rekomendasi"]]
    if alasan:
        baris.append("Alasan            : didukung evidence " + ", ".join(
            f"{r['if_teks']} ({r['id']})" for r in alasan))
    if len(proses["peringkat"]) > 1:
        lain = ", ".join(
            f"{p['jenis_oli']} {format_persen(p['cf_akhir'])}" for p in proses["peringkat"][1:]
        )
        baris.append(f"Alternatif        : {lain}")
    baris.append("Catatan: nilai CF adalah tingkat keyakinan berdasarkan basis pengetahuan, "
                 "bukan probabilitas atau jaminan kecocokan produk.")
    if proses.get("peringatan_validasi"):
        baris.append("Peringatan: " + " ".join(proses["peringatan_validasi"]))
    return "\n".join(baris)


# ---------------------------------------------------------------------------
# Proses utama
# ---------------------------------------------------------------------------
def proses_konsultasi(basis, id_jenis_motor, evidence):
    """Jalankan seluruh proses inferensi untuk satu konsultasi.

    Parameter:
        basis          : basis pengetahuan tervalidasi.
        id_jenis_motor : id faktor jenis motor (CF user otomatis 1,0).
        evidence       : dict {id_faktor: cf_user} untuk intensitas & kondisi mesin.

    Mengembalikan dict berisi fakta, spesifikasi, aturan_cocok, kombinasi,
    kandidat, peringkat (layak), tereliminasi, tanpa_evidence, log_proses,
    kesimpulan, dan versi_pengetahuan. Semua angka belum dibulatkan.
    """
    kesalahan = validasi.validasi_basis_pengetahuan(basis)
    if kesalahan:
        raise ValueError("Basis pengetahuan tidak valid:\n- " + "\n- ".join(kesalahan))
    faktor = _indeks(basis["faktor"])

    # 1-2. Terima fakta dan bentuk working memory.
    motor = faktor.get(id_jenis_motor)
    if not motor or motor["kategori"] != config.KATEGORI_JENIS_MOTOR:
        raise ValueError(f"{id_jenis_motor!r} bukan faktor jenis motor.")
    working_memory = {}
    for id_faktor, cf_user in dict(evidence).items():
        data = faktor.get(id_faktor)
        if data is None:
            raise ValueError(f"Faktor {id_faktor} tidak ada di basis pengetahuan.")
        if data["kategori"] == config.KATEGORI_JENIS_MOTOR:
            raise ValueError("Jenis motor tidak boleh dikirim sebagai evidence CF.")
        working_memory[id_faktor] = validasi_cf(cf_user, f"CF user {id_faktor}")

    # Jenis motor -> spesifikasi (aturan spesifikasi, bukan evidence CF).
    spek = tentukan_spesifikasi(basis, id_jenis_motor)

    # 3-5. Cocokkan evidence dengan aturan, ambil CF pakar, hitung CF(H,E).
    aturan_cocok = cocokkan_aturan(basis, working_memory)

    # 7-8. Kelompokkan per hipotesis dan kombinasikan.
    cf_akhir, langkah = kombinasikan_per_hipotesis(aturan_cocok)

    # 9. Ranking, 10. filter kelayakan spesifikasi.
    kandidat = ranking_rekomendasi(basis, cf_akhir)
    layak, tereliminasi = filter_spesifikasi(basis, kandidat, spek)
    tanpa_evidence = [r["jenis_oli"] for r in basis["rekomendasi"] if r["id"] not in cf_akhir]

    # 11. Susun hasil dan penjelasan.
    proses = {
        "versi_pengetahuan": basis["versi"],
        "fakta": {
            "jenis_motor": {"id": motor["id"], "nama": motor["nama"],
                            "cf_user": config.CF_JENIS_MOTOR},
            "evidence": [
                {"id": f, "nama": faktor[f]["nama"], "kategori": faktor[f]["kategori"],
                 "cf_user": cf}
                for f, cf in working_memory.items()
            ],
        },
        "spesifikasi": {"jenis_motor": motor["nama"], "dibutuhkan": spek,
                        "teks": format_jaso(spek)},
        "aturan_cocok": aturan_cocok,
        "kombinasi": langkah,
        "kandidat": kandidat,
        "peringkat": layak,
        "tereliminasi": tereliminasi,
        "tanpa_evidence": tanpa_evidence,
        "rekomendasi_basis": [{"id": r["id"], "jenis_oli": r["jenis_oli"]}
                              for r in basis["rekomendasi"]],
    }
    proses["peringatan_validasi"] = buat_peringatan_validasi(proses)
    proses["kesimpulan"] = buat_kesimpulan(proses)
    proses["log_proses"] = buat_log_proses(proses)
    return proses


def buat_peringatan_validasi(proses):
    """Daftar peringatan bila hasil memakai data pakar yang belum divalidasi."""
    peringatan = []
    aturan = [r["id"] for r in proses["aturan_cocok"]
              if r["status_validasi"] != config.STATUS_TERVALIDASI]
    if aturan:
        peringatan.append(f"CF pakar aturan {', '.join(aturan)} belum divalidasi pakar.")
    spek = [p["jenis_oli"] for p in proses["peringkat"]
            if p["status_spesifikasi"] != config.STATUS_TERVALIDASI]
    if spek:
        peringatan.append(f"Spesifikasi JASO {', '.join(spek)} belum divalidasi pakar.")
    return peringatan


def jalankan_konsultasi(basis, id_jenis_motor, evidence):
    """Pembungkus ``proses_konsultasi`` dengan format hasil yang konsisten.

    Berhasil : {"status": "success", ...isi proses_konsultasi...}
    Gagal    : {"status": "error", "pesan": "..."} (tanpa exception ke GUI).
    """
    try:
        proses = proses_konsultasi(basis, id_jenis_motor, evidence)
    except (ValueError, KeyError, TypeError) as galat:
        return {"status": "error", "pesan": str(galat)}
    return {"status": "success", **proses}
