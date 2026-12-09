"""Mesin inferensi Sistem Pakar Pemilihan Oli Sepeda Motor.

Metode: forward chaining + Certainty Factor (CF).

Rumus:
    CF(H,E)       = CF_pakar x CF_user
    CF_kombinasi  = CF1 + CF2 x (1 - CF1), diulang berurutan untuk setiap
                    aturan berikutnya pada rekomendasi yang sama.
    Persentase    = CF akhir x 100

Pembulatan hanya dilakukan di tahap tampilan (lihat ``format_persen``),
tidak di tengah perhitungan.

Modul ini tidak bergantung pada tkinter agar bisa diuji terpisah.
"""

KATEGORI_JENIS_MOTOR = "jenis_motor"


def validasi_cf(nilai, nama="CF"):
    """Pastikan nilai CF berupa angka dalam rentang 0-1.

    Mengembalikan nilai sebagai float. Melempar ValueError jika tidak valid.
    """
    if isinstance(nilai, bool) or not isinstance(nilai, (int, float)):
        raise ValueError(f"{nama} harus berupa angka, bukan {nilai!r}.")
    if not 0.0 <= nilai <= 1.0:
        raise ValueError(f"{nama} harus berada di rentang 0 sampai 1, bukan {nilai}.")
    return float(nilai)


def hitung_cf_he(cf_pakar, cf_user):
    """Hitung CF(H,E) = CF_pakar x CF_user."""
    return validasi_cf(cf_pakar, "CF pakar") * validasi_cf(cf_user, "CF user")


def kombinasi_cf(cf1, cf2):
    """Kombinasikan dua CF positif: CF1 + CF2 x (1 - CF1)."""
    return cf1 + cf2 * (1 - cf1)


def format_persen(cf):
    """Ubah CF (0-1) menjadi teks persentase 2 desimal dengan koma, mis. '92,10%'."""
    return f"{cf * 100:.2f}".replace(".", ",") + "%"


def format_angka(nilai):
    """Tampilkan angka tanpa nol berlebih dengan koma desimal, mis. 0.896 -> '0,896'."""
    return f"{nilai:g}".replace(".", ",")


def _indeks(daftar):
    """Buat kamus {id: objek} dari daftar objek yang memiliki kunci 'id'."""
    return {item["id"]: item for item in daftar}


def tentukan_spesifikasi(basis, fakta):
    """Tentukan spesifikasi oli (JASO) dari faktor jenis motor pada fakta.

    Spesifikasi tidak diranking dengan CF, melainkan langsung mengikuti
    jenis motor yang dipilih. Mengembalikan None jika tidak ditemukan.
    """
    for item in basis.get("spesifikasi", []):
        if item["id_faktor"] in fakta:
            return item["spesifikasi"]
    return None


def jalankan_inferensi(basis, fakta):
    """Jalankan forward chaining + Certainty Factor.

    Parameter:
        basis : dict basis pengetahuan (isi data/basis_pengetahuan.json).
        fakta : dict {id_faktor: cf_user} atau daftar pasangan
                (id_faktor, cf_user).

    Mengembalikan dict:
        hasil           : daftar rekomendasi terurut dari CF terbesar, tiap
                          item berisi id_rekomendasi, nama, spesifikasi,
                          cf_akhir, persentase (belum dibulatkan).
        spesifikasi     : spesifikasi oli sesuai jenis motor (atau None).
        aturan_terpakai : daftar aturan yang terpicu beserta cf_pakar,
                          cf_user, dan cf_hasil (CF(H,E)).
        langkah         : daftar teks langkah perhitungan untuk Log Proses
                          (subsistem penjelasan).
    """
    fakta = dict(fakta)
    faktor = _indeks(basis["faktor"])
    rekomendasi = _indeks(basis["rekomendasi"])

    # 1. Validasi fakta.
    for id_faktor, cf_user in fakta.items():
        if id_faktor not in faktor:
            raise ValueError(f"Faktor {id_faktor} tidak ada di basis pengetahuan.")
        fakta[id_faktor] = validasi_cf(cf_user, f"CF user {id_faktor}")

    langkah = ["Fakta diterima:"]
    for id_faktor, cf_user in fakta.items():
        langkah.append(f"  {id_faktor} {faktor[id_faktor]['nama']} (CF user = {format_angka(cf_user)})")

    # 2-3. Forward chaining: cari aturan yang faktornya ada di fakta, hitung CF(H,E).
    aturan_terpakai = []
    langkah.append("Aturan yang terpicu:")
    for aturan in basis["aturan"]:
        id_faktor = aturan["id_faktor"]
        if id_faktor not in fakta:
            continue
        if aturan["id_rekomendasi"] not in rekomendasi:
            raise ValueError(
                f"Aturan {aturan['id']} merujuk rekomendasi {aturan['id_rekomendasi']} yang tidak ada."
            )
        cf_user = fakta[id_faktor]
        cf_hasil = hitung_cf_he(aturan["cf_pakar"], cf_user)
        aturan_terpakai.append({
            "id": aturan["id"],
            "id_faktor": id_faktor,
            "id_rekomendasi": aturan["id_rekomendasi"],
            "cf_pakar": aturan["cf_pakar"],
            "cf_user": cf_user,
            "cf_hasil": cf_hasil,
        })
        langkah.append(
            f"  {aturan['id']}: IF {faktor[id_faktor]['nama']} THEN "
            f"{rekomendasi[aturan['id_rekomendasi']]['nama']} -> "
            f"CF(H,E) = {format_angka(aturan['cf_pakar'])} x {format_angka(cf_user)} = {format_angka(cf_hasil)}"
        )
    if not aturan_terpakai:
        langkah.append("  (tidak ada aturan yang terpicu)")

    # 4. Kelompokkan per rekomendasi dan kombinasikan berurutan.
    cf_per_rekomendasi = {}
    langkah.append("Kombinasi CF per rekomendasi:")
    for item in aturan_terpakai:
        id_rek = item["id_rekomendasi"]
        nama_rek = rekomendasi[id_rek]["nama"]
        if id_rek not in cf_per_rekomendasi:
            cf_per_rekomendasi[id_rek] = item["cf_hasil"]
            langkah.append(f"  {nama_rek}: CF awal ({item['id']}) = {format_angka(item['cf_hasil'])}")
        else:
            cf_lama = cf_per_rekomendasi[id_rek]
            cf_baru = kombinasi_cf(cf_lama, item["cf_hasil"])
            cf_per_rekomendasi[id_rek] = cf_baru
            langkah.append(
                f"  {nama_rek}: {format_angka(cf_lama)} + {format_angka(item['cf_hasil'])} x (1 - {format_angka(cf_lama)}) "
                f"= {format_angka(cf_baru)} ({item['id']})"
            )

    # 5. Urutkan dari CF terbesar (urutan stabil sesuai kemunculan bila seri).
    spesifikasi = tentukan_spesifikasi(basis, fakta)
    hasil = [
        {
            "id_rekomendasi": id_rek,
            "nama": rekomendasi[id_rek]["nama"],
            "spesifikasi": spesifikasi,
            "cf_akhir": cf,
            "persentase": cf * 100,
        }
        for id_rek, cf in cf_per_rekomendasi.items()
    ]
    hasil.sort(key=lambda h: h["cf_akhir"], reverse=True)

    langkah.append("Ranking akhir:")
    for nomor, item in enumerate(hasil, start=1):
        teks_spek = f" {spesifikasi}" if spesifikasi else ""
        langkah.append(f"  {nomor}. {item['nama']}{teks_spek} - {format_persen(item['cf_akhir'])}")

    # 6. Kembalikan hasil beserta jejak penjelasan.
    return {
        "hasil": hasil,
        "spesifikasi": spesifikasi,
        "aturan_terpakai": aturan_terpakai,
        "langkah": langkah,
    }
