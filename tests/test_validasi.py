"""Unit test validasi input customer, faktor, dan basis pengetahuan."""

import os
import sys
import unittest

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AKAR)

import data_manager  # noqa: E402
import validasi  # noqa: E402
from validasi import ValidasiError  # noqa: E402


def form_valid(**ubah):
    form = {
        "nama": "Andi",
        "no_hp": "081234567890",
        "merek_tipe_motor": "Honda Vario 160",
        "jenis_motor": "F02",
        "intensitas": "F04",
        "keyakinan_intensitas": "Yakin",
        "kondisi_mesin": {"F08": "Sangat Yakin", "F10": "Tidak Yakin"},
    }
    form.update(ubah)
    return form


class TestCustomer(unittest.TestCase):
    def test_nama_valid(self):
        self.assertEqual(validasi.validasi_nama("  Andi  "), "Andi")
        self.assertEqual(validasi.validasi_nama("Siti Nur'aini"), "Siti Nur'aini")

    def test_nama_tidak_valid(self):
        for nama in ("", "   ", "A", "12345", "!!!", "Andi123", None):
            with self.assertRaises(ValueError, msg=repr(nama)):
                validasi.validasi_nama(nama)

    def test_no_hp_dinormalisasi(self):
        for masukan in ("081234567890", "6281234567890", "+6281234567890",
                        "0812-3456-7890", "+62 812 3456 7890"):
            self.assertEqual(validasi.validasi_no_hp(masukan), "081234567890", masukan)

    def test_no_hp_tidak_valid(self):
        for masukan in ("", "   ", "08123", "0812345678901234", "08abc4567890",
                        "0712345678", "0801234567", "+1 812 3456 7890", "0812.3456.7890",
                        "٠٨١٢٣٤٥٦٧٨٩"):
            with self.assertRaises(ValueError, msg=repr(masukan)):
                validasi.validasi_no_hp(masukan)

    def test_no_hp_panjang_batas(self):
        self.assertEqual(validasi.validasi_no_hp("0812345678"), "0812345678")  # 10 digit
        self.assertEqual(validasi.validasi_no_hp("0812345678901"), "0812345678901")  # 13 digit

    def test_merek(self):
        self.assertEqual(validasi.validasi_merek_motor("  Honda Vario 160 "), "Honda Vario 160")
        with self.assertRaises(ValueError):
            validasi.validasi_merek_motor("   ")


class TestKonsultasi(unittest.TestCase):
    def setUp(self):
        self.basis = data_manager.load_knowledge_base()

    def test_form_valid(self):
        hasil = validasi.validasi_konsultasi(self.basis, form_valid(no_hp="+6281234567890"))
        self.assertEqual(hasil["customer"]["no_hp"], "081234567890")
        self.assertEqual(hasil["jenis_motor"], "F02")
        self.assertEqual(hasil["evidence"], {"F04": 0.8, "F08": 1.0, "F10": 0.2})

    def test_skala_keyakinan(self):
        self.assertEqual(
            [validasi.nilai_keyakinan(l) for l in
             ("Tidak Yakin", "Kurang Yakin", "Cukup Yakin", "Yakin", "Sangat Yakin")],
            [0.2, 0.4, 0.6, 0.8, 1.0])

    def test_kesalahan_dikumpulkan(self):
        with self.assertRaises(ValidasiError) as ctx:
            validasi.validasi_konsultasi(self.basis, form_valid(
                nama="", jenis_motor=None, keyakinan_intensitas=None, kondisi_mesin={}))
        self.assertEqual(len(ctx.exception.daftar_pesan), 4)

    def test_keyakinan_kondisi_wajib(self):
        with self.assertRaises(ValidasiError):
            validasi.validasi_konsultasi(self.basis, form_valid(kondisi_mesin={"F08": None}))

    def test_normal_eksklusif(self):
        with self.assertRaises(ValidasiError):
            validasi.validasi_konsultasi(
                self.basis, form_valid(kondisi_mesin={"F07": "Yakin", "F08": "Yakin"}))

    def test_faktor_salah_kategori(self):
        with self.assertRaises(ValidasiError):
            validasi.validasi_konsultasi(self.basis, form_valid(jenis_motor="F04"))
        with self.assertRaises(ValidasiError):
            validasi.validasi_konsultasi(self.basis, form_valid(kondisi_mesin={"F01": "Yakin"}))


class TestBasisPengetahuan(unittest.TestCase):
    def setUp(self):
        self.basis = data_manager.load_knowledge_base()

    def aturan(self, **ubah):
        a = {"id": "A99", "kondisi": ["F06"], "operator": "AND", "then": "R02", "cf_pakar": 0.5}
        a.update(ubah)
        return a

    def test_basis_bawaan_valid(self):
        self.assertEqual(validasi.validasi_basis_pengetahuan(self.basis), [])

    def test_aturan_valid(self):
        self.assertEqual(validasi.validasi_aturan(self.basis, self.aturan()), [])

    def test_aturan_tidak_valid(self):
        for ubah in (
            {"kondisi": ["F03"]},          # jenis motor sebagai evidence
            {"kondisi": ["F99"]},          # faktor tidak ada
            {"kondisi": []},
            {"kondisi": ["F06", "F06"]},
            {"then": "R99"},
            {"cf_pakar": 1.5},
            {"cf_pakar": -0.2},
            {"cf_pakar": "0.5"},
            {"operator": "XOR"},
            {"id": ""},
            {"kondisi": ["F04", "F05"], "operator": "AND"},  # dua intensitas
            {"kondisi": ["F07", "F08"], "operator": "AND"},  # Normal + kondisi lain
            {"status_validasi": "sudah"},  # status tidak dikenal
        ):
            with self.subTest(ubah=ubah):
                self.assertTrue(validasi.validasi_aturan(self.basis, self.aturan(**ubah)))

    def test_or_dua_intensitas_diizinkan(self):
        self.assertEqual(validasi.validasi_aturan(
            self.basis, self.aturan(kondisi=["F04", "F05"], operator="OR")), [])

    def test_id_aturan_ganda(self):
        self.basis["aturan"].append(self.aturan(id="A01"))
        self.assertTrue(any("ganda" in k for k in validasi.validasi_basis_pengetahuan(self.basis)))

    def test_aturan_duplikat_evidence(self):
        self.basis["aturan"].append(self.aturan(kondisi=["F05"], then="R02"))
        self.assertTrue(any("sama dengan aturan A01" in k
                            for k in validasi.validasi_basis_pengetahuan(self.basis)))

    def test_jenis_motor_wajib_punya_spesifikasi(self):
        self.basis["spesifikasi_motor"] = self.basis["spesifikasi_motor"][1:]
        self.assertTrue(validasi.validasi_basis_pengetahuan(self.basis))

    def test_status_validasi(self):
        self.assertEqual(validasi.status_validasi({}), "belum divalidasi")
        self.assertEqual(validasi.status_validasi({"status_validasi": "tervalidasi"}),
                         "tervalidasi")
        self.basis["rekomendasi"][0]["status_validasi"] = "x"
        self.assertTrue(validasi.validasi_basis_pengetahuan(self.basis))

    def test_kode_jaso_tidak_dikenal(self):
        self.basis["rekomendasi"][0]["spesifikasi_jaso"] = ["MC"]
        self.assertTrue(validasi.validasi_basis_pengetahuan(self.basis))

    def test_parse_cf_pakar(self):
        self.assertEqual(validasi.parse_cf_pakar("0,8"), 0.8)
        self.assertEqual(validasi.parse_cf_pakar(" 1 "), 1.0)
        # Skala keyakinan yang sama dengan CF user.
        self.assertEqual(validasi.parse_cf_pakar("Yakin"), 0.8)
        self.assertEqual(validasi.parse_cf_pakar("sangat yakin"), 1.0)
        self.assertEqual(validasi.parse_cf_pakar("Cukup Yakin (0,6)"), 0.6)
        self.assertEqual(validasi.parse_cf_pakar("Tidak Yakin (0.2)"), 0.2)
        for teks in ("", "abc", "1.2", "-0.1", "Yakin (0,6)", "Ragu"):
            with self.assertRaises(ValueError):
                validasi.parse_cf_pakar(teks)

    def test_parse_daftar_jaso(self):
        self.assertEqual(validasi.parse_daftar_jaso("ma, JASO MA2, ma"), ["MA", "MA2"])
        self.assertEqual(validasi.parse_daftar_jaso(""), [])
        with self.assertRaises(ValueError):
            validasi.parse_daftar_jaso("MA, XX")


if __name__ == "__main__":
    unittest.main()
