"""Validasi input konsultasi dan basis pengetahuan.

Semua data dari pengguna diperiksa di sini sebelum masuk ke mesin inferensi
atau disimpan ke file JSON. Modul ini tidak mengimpor tkinter.

Fungsi validasi field tunggal (``validasi_nama``, ``validasi_no_hp``, dst.)
mengembalikan nilai yang sudah dibersihkan/dinormalisasi atau melempar
``ValueError`` berisi pesan bahasa Indonesia. ``validasi_konsultasi``
mengumpulkan semua kesalahan lalu melempar ``ValidasiError``.
"""

import re

import config

# 08 + digit operator (1-9) + 7..10 digit -> total 10..13 digit dalam format 08.
POLA_NO_HP = re.compile(r"(?:\+62|62|0)(8[1-9][0-9]{7,10})", re.ASCII)
KARAKTER_NAMA_TAMBAHAN = set(" .'-")


class ValidasiError(ValueError):
    """Kesalahan validasi yang dapat memuat beberapa pesan sekaligus."""

    def __init__(self, daftar_pesan):
        if isinstance(daftar_pesan, str):
            daftar_pesan = [daftar_pesan]
        self.daftar_pesan = list(daftar_pesan)
        super().__init__("\n".join(self.daftar_pesan))


def _teks(nilai):
    """Kembalikan string yang sudah di-trim, atau '' jika bukan string."""
    return nilai.strip() if isinstance(nilai, str) else ""


def _adalah_angka(nilai):
    return isinstance(nilai, (int, float)) and not isinstance(nilai, bool)


# ---------------------------------------------------------------------------
# Data customer
# ---------------------------------------------------------------------------
def validasi_nama(nama):
    """Validasi Nama Customer: wajib, minimal 2 karakter, harus berisi huruf."""
    nama = _teks(nama)
    if not nama:
        raise ValueError("Nama Customer wajib diisi.")
    if len(nama) < 2:
        raise ValueError("Nama Customer minimal 2 karakter.")
    if not any(c.isalpha() for c in nama):
        raise ValueError("Nama Customer tidak boleh hanya berupa angka atau simbol.")
    if any(not (c.isalpha() or c in KARAKTER_NAMA_TAMBAHAN) for c in nama):
        raise ValueError(
            "Nama Customer hanya boleh berisi huruf, spasi, titik, apostrof, atau tanda hubung."
        )
    return nama


def validasi_no_hp(no_hp):
    """Validasi No. HP seluler Indonesia dan normalisasi ke format 08xxxxxxxxxx.

    Format yang diterima: 08..., 628..., +628... Spasi dan tanda hubung
    pemisah (mis. 0812-3456-7890) diabaikan. Validasi ini hanya memeriksa
    format, bukan memastikan nomor benar-benar aktif.
    """
    teks = _teks(no_hp)
    if not teks:
        raise ValueError("No. HP wajib diisi.")
    ringkas = re.sub(r"[ \-]", "", teks)
    if not re.fullmatch(r"\+?[0-9]+", ringkas):
        raise ValueError("No. HP hanya boleh berisi angka (boleh diawali +62).")
    cocok = POLA_NO_HP.fullmatch(ringkas)
    if not cocok:
        raise ValueError(
            "Format No. HP tidak valid. Gunakan 08xxxxxxxxxx, 628xxxxxxxxxx, atau "
            "+628xxxxxxxxxx (10-13 digit bila ditulis dengan awalan 08)."
        )
    return "0" + cocok.group(1)


def validasi_merek_motor(merek):
    """Validasi Merek/Tipe Motor: wajib diisi, disimpan setelah trimming."""
    merek = _teks(merek)
    if not merek:
        raise ValueError("Merek/Tipe Motor wajib diisi.")
    return merek


# ---------------------------------------------------------------------------
# Faktor konsultasi
# ---------------------------------------------------------------------------
def nilai_keyakinan(label):
    """Ubah label keyakinan (mis. 'Yakin') menjadi nilai CF user (mis. 0.8)."""
    for teks, nilai in config.SKALA_KEYAKINAN:
        if teks == label:
            return nilai
    raise ValueError(f"Pilihan keyakinan {label!r} tidak dikenal.")


def label_keyakinan(nilai):
    """Kebalikan ``nilai_keyakinan``: 0.8 -> 'Yakin' (None jika tidak ada)."""
    for teks, angka in config.SKALA_KEYAKINAN:
        if abs(angka - nilai) < 1e-9:
            return teks
    return None


def _faktor_per_id(basis):
    return {f["id"]: f for f in basis.get("faktor", [])}


def validasi_faktor(basis, form):
    """Validasi pilihan faktor dari form konsultasi.

    ``form`` berisi:
        jenis_motor          : id faktor atau None
        intensitas           : id faktor atau None
        keyakinan_intensitas : label keyakinan atau None
        kondisi_mesin        : dict {id faktor: label keyakinan atau None}

    Mengembalikan (hasil, daftar_kesalahan). ``hasil`` berisi
    ``jenis_motor`` (id) dan ``evidence`` (dict {id: cf_user}).
    """
    kesalahan = []
    faktor = _faktor_per_id(basis)
    evidence = {}

    id_motor = form.get("jenis_motor")
    if not id_motor:
        kesalahan.append("Pilih salah satu Jenis Motor.")
    elif faktor.get(id_motor, {}).get("kategori") != config.KATEGORI_JENIS_MOTOR:
        kesalahan.append("Jenis Motor yang dipilih tidak ada di basis pengetahuan.")

    id_intensitas = form.get("intensitas")
    if not id_intensitas:
        kesalahan.append("Pilih salah satu Intensitas Penggunaan.")
    elif faktor.get(id_intensitas, {}).get("kategori") != config.KATEGORI_INTENSITAS:
        kesalahan.append("Intensitas Penggunaan yang dipilih tidak ada di basis pengetahuan.")
    else:
        label = form.get("keyakinan_intensitas")
        if not label:
            kesalahan.append("Pilih tingkat keyakinan untuk Intensitas Penggunaan.")
        else:
            try:
                evidence[id_intensitas] = nilai_keyakinan(label)
            except ValueError as e:
                kesalahan.append(str(e))

    kondisi = form.get("kondisi_mesin") or {}
    if not kondisi:
        kesalahan.append("Pilih minimal satu Kondisi Mesin.")
    ada_eksklusif = False
    for id_kondisi, label in kondisi.items():
        data = faktor.get(id_kondisi)
        if not data or data.get("kategori") != config.KATEGORI_KONDISI:
            kesalahan.append(f"Kondisi Mesin {id_kondisi} tidak ada di basis pengetahuan.")
            continue
        if data.get("tipe_input") == "exclusive":
            ada_eksklusif = True
        if not label:
            kesalahan.append(f"Pilih tingkat keyakinan untuk kondisi '{data['nama']}'.")
            continue
        try:
            evidence[id_kondisi] = nilai_keyakinan(label)
        except ValueError as e:
            kesalahan.append(str(e))
    if ada_eksklusif and len(kondisi) > 1:
        kesalahan.append("Kondisi 'Normal' tidak boleh dipilih bersama kondisi lain.")

    return {"jenis_motor": id_motor, "evidence": evidence}, kesalahan


def validasi_konsultasi(basis, form):
    """Validasi seluruh form konsultasi (customer + faktor).

    Mengembalikan dict siap pakai:
        customer    : {nama, no_hp (sudah dinormalisasi), merek_tipe_motor}
        jenis_motor : id faktor jenis motor
        evidence    : {id faktor: cf_user}
    Melempar ``ValidasiError`` berisi semua pesan kesalahan.
    """
    kesalahan = []
    customer = {}
    for kunci, fungsi in (
        ("nama", validasi_nama),
        ("no_hp", validasi_no_hp),
        ("merek_tipe_motor", validasi_merek_motor),
    ):
        try:
            customer[kunci] = fungsi(form.get(kunci))
        except ValueError as e:
            kesalahan.append(str(e))

    hasil_faktor, kesalahan_faktor = validasi_faktor(basis, form)
    kesalahan.extend(kesalahan_faktor)
    if kesalahan:
        raise ValidasiError(kesalahan)
    return {"customer": customer, **hasil_faktor}


# ---------------------------------------------------------------------------
# Input admin (form Kelola Pengetahuan)
# ---------------------------------------------------------------------------
def parse_cf_pakar(teks):
    """Ubah teks CF pakar menjadi float 0-1.

    CF pakar memakai skala keyakinan yang sama dengan CF user, sehingga
    jawaban pakar dapat ditulis sebagai label ('Yakin'), pilihan form
    ('Yakin (0,8)'), atau angka ('0,8' / '0.8').
    """
    teks = _teks(teks)
    if not teks:
        raise ValueError("CF Pakar wajib diisi.")
    pilihan = re.fullmatch(r"(.*?)\s*\(\s*([0-9.,]+)\s*\)", teks)
    label = pilihan.group(1) if pilihan else teks
    for nama, nilai in config.SKALA_KEYAKINAN:
        if nama.lower() == label.strip().lower():
            if pilihan and abs(float(pilihan.group(2).replace(",", ".")) - nilai) > 1e-9:
                raise ValueError(f"Nilai {nama} pada skala keyakinan adalah "
                                 f"{str(nilai).replace('.', ',')}.")
            return nilai
    teks = teks.replace(",", ".")
    try:
        nilai = float(teks)
    except ValueError:
        raise ValueError("CF Pakar harus berupa pilihan skala keyakinan "
                         "(mis. Yakin) atau angka, contoh 0,8.") from None
    if not 0.0 <= nilai <= 1.0:
        raise ValueError("CF Pakar harus berada pada rentang 0 sampai 1.")
    return nilai


def parse_daftar_jaso(teks):
    """Ubah teks 'MA, MA2' menjadi ['MA', 'MA2'] dan periksa kodenya."""
    hasil = []
    for bagian in _teks(teks).replace(";", ",").split(","):
        kode = bagian.strip().upper().replace("JASO", "").strip()
        if not kode:
            continue
        if kode not in config.KODE_JASO:
            raise ValueError(
                f"Kode JASO {kode!r} tidak dikenal. Pilihan: {', '.join(config.KODE_JASO)}."
            )
        if kode not in hasil:
            hasil.append(kode)
    return hasil


# ---------------------------------------------------------------------------
# Basis pengetahuan
# ---------------------------------------------------------------------------
def _validasi_daftar_jaso(nilai, konteks, boleh_kosong):
    if not isinstance(nilai, list) or not all(isinstance(k, str) for k in nilai):
        return [f"{konteks}: spesifikasi_jaso harus berupa daftar kode JASO."]
    if not nilai and not boleh_kosong:
        return [f"{konteks}: spesifikasi_jaso tidak boleh kosong."]
    salah = [k for k in nilai if k not in config.KODE_JASO]
    if salah:
        return [f"{konteks}: kode JASO tidak dikenal {salah}."]
    if len(set(nilai)) != len(nilai):
        return [f"{konteks}: kode JASO tidak boleh berulang."]
    return []


def validasi_aturan(basis, aturan):
    """Periksa satu aturan IF-THEN terhadap faktor dan rekomendasi pada basis.

    Mengembalikan daftar pesan kesalahan (kosong jika valid).
    """
    kesalahan = []
    faktor = _faktor_per_id(basis)
    rekomendasi = {r.get("id") for r in basis.get("rekomendasi", [])}
    id_aturan = aturan.get("id")
    label = f"Aturan {id_aturan}" if id_aturan else "Aturan"

    if not isinstance(id_aturan, str) or not id_aturan.strip():
        kesalahan.append("ID aturan wajib diisi.")

    kondisi = aturan.get("kondisi")
    if not isinstance(kondisi, list) or not kondisi:
        kesalahan.append(f"{label}: kondisi IF minimal satu faktor.")
        kondisi = []
    elif len(set(kondisi)) != len(kondisi):
        kesalahan.append(f"{label}: faktor pada kondisi IF tidak boleh berulang.")

    for id_faktor in kondisi:
        data = faktor.get(id_faktor)
        if data is None:
            kesalahan.append(f"{label}: faktor {id_faktor} tidak ada di basis pengetahuan.")
        elif data.get("kategori") == config.KATEGORI_JENIS_MOTOR:
            kesalahan.append(
                f"{label}: jenis motor ({data['nama']}) hanya menentukan spesifikasi JASO "
                "dan tidak boleh menjadi evidence jenis oli."
            )

    operator = aturan.get("operator")
    if operator not in config.OPERATOR_ATURAN:
        kesalahan.append(f"{label}: operator harus AND atau OR.")
    elif operator == "AND" and len(kondisi) > 1:
        data_kondisi = [faktor[f] for f in kondisi if f in faktor]
        jumlah_intensitas = sum(
            1 for d in data_kondisi if d.get("kategori") == config.KATEGORI_INTENSITAS
        )
        if jumlah_intensitas > 1:
            kesalahan.append(
                f"{label}: AND dengan lebih dari satu intensitas tidak mungkin terpenuhi "
                "karena pengguna hanya memilih satu intensitas."
            )
        jumlah_kondisi = sum(
            1 for d in data_kondisi if d.get("kategori") == config.KATEGORI_KONDISI
        )
        ada_eksklusif = any(d.get("tipe_input") == "exclusive" for d in data_kondisi)
        if ada_eksklusif and jumlah_kondisi > 1:
            kesalahan.append(
                f"{label}: AND yang memuat kondisi eksklusif (Normal) bersama kondisi mesin "
                "lain tidak mungkin terpenuhi."
            )

    if aturan.get("then") not in rekomendasi:
        kesalahan.append(f"{label}: THEN harus mengacu pada rekomendasi yang tersedia.")

    cf = aturan.get("cf_pakar")
    if not _adalah_angka(cf) or not 0.0 <= cf <= 1.0:
        kesalahan.append(f"{label}: CF Pakar harus berupa angka pada rentang 0 sampai 1.")

    kesalahan.extend(_validasi_status(aturan, label))
    return kesalahan


def _validasi_status(data, label):
    """``status_validasi`` opsional; bila diisi harus salah satu STATUS_VALIDASI."""
    status = data.get("status_validasi", config.STATUS_BELUM_VALID)
    if status not in config.STATUS_VALIDASI:
        return [f"{label}: status validasi harus salah satu dari "
                f"{', '.join(config.STATUS_VALIDASI)}."]
    return []


def status_validasi(data):
    """Status validasi data pakar; data tanpa status dianggap belum divalidasi."""
    return data.get("status_validasi", config.STATUS_BELUM_VALID)


def _kunci_aturan(aturan):
    """Kunci untuk mendeteksi aturan ganda (evidence yang sama digabung dua kali)."""
    kondisi = aturan.get("kondisi") or []
    operator = aturan.get("operator") if len(kondisi) > 1 else "-"
    return (frozenset(kondisi), operator, aturan.get("then"))


def validasi_basis_pengetahuan(basis):
    """Periksa struktur dan relasi basis pengetahuan secara menyeluruh.

    Mengembalikan daftar pesan kesalahan (kosong jika valid).
    """
    if not isinstance(basis, dict):
        return ["Basis pengetahuan harus berupa objek JSON."]

    kesalahan = []
    for kunci in ("faktor", "spesifikasi_motor", "rekomendasi", "aturan"):
        if not isinstance(basis.get(kunci), list):
            kesalahan.append(f"Bagian '{kunci}' wajib ada dan berupa daftar.")
    if not isinstance(basis.get("versi"), str) or not basis.get("versi"):
        kesalahan.append("Bagian 'versi' wajib ada dan berupa teks, contoh \"1.0\".")
    if kesalahan:
        return kesalahan

    # Faktor
    id_faktor = set()
    for f in basis["faktor"]:
        if not isinstance(f, dict):
            kesalahan.append("Setiap faktor harus berupa objek.")
            continue
        fid = f.get("id")
        if not isinstance(fid, str) or not fid.strip():
            kesalahan.append("Setiap faktor wajib memiliki ID.")
            continue
        if fid in id_faktor:
            kesalahan.append(f"ID faktor {fid} ganda.")
        id_faktor.add(fid)
        if not isinstance(f.get("nama"), str) or not f["nama"].strip():
            kesalahan.append(f"Faktor {fid}: nama wajib diisi.")
        kategori = f.get("kategori")
        if kategori not in config.KATEGORI_FAKTOR:
            kesalahan.append(f"Faktor {fid}: kategori {kategori!r} tidak dikenal.")
        elif f.get("tipe_input") not in config.TIPE_INPUT_PER_KATEGORI[kategori]:
            kesalahan.append(
                f"Faktor {fid}: tipe input untuk kategori {kategori} harus salah satu dari "
                f"{', '.join(config.TIPE_INPUT_PER_KATEGORI[kategori])}."
            )
    for kategori in config.KATEGORI_FAKTOR:
        if not any(isinstance(f, dict) and f.get("kategori") == kategori for f in basis["faktor"]):
            kesalahan.append(f"Minimal satu faktor kategori {config.LABEL_KATEGORI[kategori]} harus ada.")

    # Spesifikasi motor (jenis motor -> JASO)
    faktor = _faktor_per_id(basis)
    motor_terpetakan = set()
    for s in basis["spesifikasi_motor"]:
        if not isinstance(s, dict):
            kesalahan.append("Setiap spesifikasi motor harus berupa objek.")
            continue
        fid = s.get("id_faktor")
        if faktor.get(fid, {}).get("kategori") != config.KATEGORI_JENIS_MOTOR:
            kesalahan.append(f"Spesifikasi motor merujuk {fid!r} yang bukan faktor jenis motor.")
            continue
        if fid in motor_terpetakan:
            kesalahan.append(f"Spesifikasi untuk jenis motor {fid} ganda.")
        motor_terpetakan.add(fid)
        kesalahan.extend(
            _validasi_daftar_jaso(s.get("spesifikasi_jaso"), f"Spesifikasi motor {fid}", False)
        )
    for fid, f in faktor.items():
        if f.get("kategori") == config.KATEGORI_JENIS_MOTOR and fid not in motor_terpetakan:
            kesalahan.append(f"Jenis motor {fid} ({f.get('nama')}) belum memiliki spesifikasi JASO.")

    # Rekomendasi
    id_rek = set()
    for r in basis["rekomendasi"]:
        if not isinstance(r, dict):
            kesalahan.append("Setiap rekomendasi harus berupa objek.")
            continue
        rid = r.get("id")
        if not isinstance(rid, str) or not rid.strip():
            kesalahan.append("Setiap rekomendasi wajib memiliki ID.")
            continue
        if rid in id_rek:
            kesalahan.append(f"ID rekomendasi {rid} ganda.")
        id_rek.add(rid)
        if not isinstance(r.get("jenis_oli"), str) or not r["jenis_oli"].strip():
            kesalahan.append(f"Rekomendasi {rid}: jenis oli wajib diisi.")
        kesalahan.extend(
            _validasi_daftar_jaso(r.get("spesifikasi_jaso"), f"Rekomendasi {rid}", True)
        )
        kesalahan.extend(_validasi_status(r, f"Rekomendasi {rid}"))
        for kunci in ("kekentalan_sae", "interval_penggantian", "informasi"):
            if not isinstance(r.get(kunci, ""), str):
                kesalahan.append(f"Rekomendasi {rid}: {kunci} harus berupa teks.")
    if not id_rek:
        kesalahan.append("Minimal satu rekomendasi harus ada.")

    # Aturan
    id_aturan = set()
    kunci_terpakai = {}
    for a in basis["aturan"]:
        if not isinstance(a, dict):
            kesalahan.append("Setiap aturan harus berupa objek.")
            continue
        kesalahan.extend(validasi_aturan(basis, a))
        aid = a.get("id")
        if aid in id_aturan:
            kesalahan.append(f"ID aturan {aid} ganda.")
        id_aturan.add(aid)
        if isinstance(a.get("kondisi"), list):
            kunci = _kunci_aturan(a)
            if kunci in kunci_terpakai:
                kesalahan.append(
                    f"Aturan {aid} sama dengan aturan {kunci_terpakai[kunci]} "
                    "(evidence yang sama tidak boleh digabungkan dua kali)."
                )
            else:
                kunci_terpakai[kunci] = aid

    return kesalahan
