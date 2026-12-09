"""Unit test mesin Certainty Factor (pencocokan aturan, CF, kombinasi, filter JASO)."""

import copy
import os
import sys
import unittest

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AKAR)

import data_manager  # noqa: E402
import inferensi  # noqa: E402

# Kasus uji wajib: Sport (spesifikasi), Jarak jauh (0,6), Cepat panas (0,4).
MOTOR_WAJIB = "F03"
EVIDENCE_WAJIB = {"F05": 0.6, "F10": 0.4}


def muat_basis():
    return data_manager.load_knowledge_base()


class TestRumusDasar(unittest.TestCase):
    def test_cf_aturan(self):
        self.assertAlmostEqual(inferensi.hitung_cf_aturan(0.9, 0.8), 0.72)

    def test_kombinasi(self):
        self.assertAlmostEqual(inferensi.kombinasi_cf(0.72, 0.60), 0.888)

    def test_format_persen(self):
        self.assertEqual(inferensi.format_persen(0.92096), "92,10%")
        self.assertEqual(inferensi.format_persen(0.6048), "60,48%")
        self.assertEqual(inferensi.format_persen(0.888), "88,80%")

    def test_format_angka(self):
        self.assertEqual(inferensi.format_angka(0.4224), "0,4224")
        self.assertEqual(inferensi.format_angka(1.0), "1,0")

    def test_format_jaso(self):
        self.assertEqual(inferensi.format_jaso(["MB"]), "JASO MB")
        self.assertEqual(inferensi.format_jaso(["MA", "MA2"]), "JASO MA atau JASO MA2")

    def test_validasi_cf_menolak_nilai_salah(self):
        for nilai in (-0.1, 1.1, True, "0.5", None):
            with self.assertRaises(ValueError):
                inferensi.validasi_cf(nilai)


class TestKasusWajib(unittest.TestCase):
    def setUp(self):
        self.proses = inferensi.proses_konsultasi(muat_basis(), MOTOR_WAJIB, EVIDENCE_WAJIB)
        self.cf = {p["id_rekomendasi"]: p["cf_akhir"] for p in self.proses["peringkat"]}

    def test_cf_sintetis(self):
        # A03: 0,6 x 0,8 = 0,48 ; A04: 0,4 x 0,6 = 0,24 ; 0,48 + 0,24 x 0,52 = 0,6048
        self.assertAlmostEqual(self.cf["R03"], 0.6048)
        self.assertEqual(inferensi.format_persen(self.cf["R03"]), "60,48%")

    def test_cf_semi_sintetis(self):
        # A01: 0,6 x 0,4 = 0,24 ; A02: 0,4 x 0,6 = 0,24 ; 0,24 + 0,24 x 0,76 = 0,4224
        self.assertAlmostEqual(self.cf["R02"], 0.4224)
        self.assertEqual(inferensi.format_persen(self.cf["R02"]), "42,24%")

    def test_tanpa_pembulatan_di_tengah(self):
        cf1 = 0.6 * 0.8
        cf2 = 0.4 * 0.6
        self.assertEqual(self.cf["R03"], cf1 + cf2 * (1 - cf1))

    def test_ranking(self):
        urutan = [p["id_rekomendasi"] for p in self.proses["peringkat"]]
        self.assertEqual(urutan, ["R03", "R02"])
        self.assertEqual([p["peringkat"] for p in self.proses["peringkat"]], [1, 2])

    def test_mineral_tanpa_evidence_tidak_diberi_cf(self):
        self.assertNotIn("R01", self.cf)
        self.assertIn("Oli Mineral", self.proses["tanpa_evidence"])

    def test_spesifikasi_sport(self):
        self.assertEqual(self.proses["spesifikasi"]["dibutuhkan"], ["MA", "MA2"])
        self.assertEqual(self.proses["tereliminasi"], [])

    def test_aturan_cocok_sekali_masing_masing(self):
        ids = [a["id"] for a in self.proses["aturan_cocok"]]
        self.assertEqual(ids, ["A01", "A02", "A03", "A04"])

    def test_log_tujuh_bagian_dari_data_aktual(self):
        log = self.proses["log_proses"]
        for judul in ("[1] FAKTA YANG DIKETAHUI", "[2] SPESIFIKASI MOTOR",
                      "[3] ATURAN YANG COCOK", "[4] PERHITUNGAN CF", "[5] KOMBINASI CF",
                      "[6] FILTER DAN RANKING", "[7] KESIMPULAN"):
            self.assertIn(judul, log)
        self.assertIn("0,48 + 0,24 x (1 - 0,48) = 0,6048", log)
        self.assertIn("60,48%", log)


class TestPemisahanJenisMotor(unittest.TestCase):
    def test_jenis_motor_tidak_mempengaruhi_cf(self):
        basis = muat_basis()
        hasil = {}
        for motor in ("F01", "F02", "F03"):
            proses = inferensi.proses_konsultasi(basis, motor, EVIDENCE_WAJIB)
            hasil[motor] = [(p["id_rekomendasi"], p["cf_akhir"]) for p in proses["kandidat"]]
        self.assertEqual(hasil["F01"], hasil["F02"])
        self.assertEqual(hasil["F02"], hasil["F03"])

    def test_matic_butuh_jaso_mb(self):
        proses = inferensi.proses_konsultasi(muat_basis(), "F02", {"F04": 0.8, "F07": 1.0})
        self.assertEqual(proses["spesifikasi"]["dibutuhkan"], ["MB"])
        self.assertEqual(proses["spesifikasi"]["teks"], "JASO MB")

    def test_jenis_motor_sebagai_evidence_ditolak(self):
        with self.assertRaises(ValueError):
            inferensi.proses_konsultasi(muat_basis(), "F03", {"F03": 1.0, "F05": 0.6})

    def test_id_jenis_motor_salah_ditolak(self):
        with self.assertRaises(ValueError):
            inferensi.proses_konsultasi(muat_basis(), "F05", {"F10": 0.6})


class TestFilterSpesifikasi(unittest.TestCase):
    def test_kandidat_tidak_memenuhi_jaso_dieliminasi(self):
        basis = muat_basis()
        basis["rekomendasi"][0]["spesifikasi_jaso"] = ["MA", "MA2"]  # Mineral tanpa MB
        proses = inferensi.proses_konsultasi(basis, "F02", {"F04": 1.0, "F08": 0.8})
        layak = [p["id_rekomendasi"] for p in proses["peringkat"]]
        tereliminasi = [t["id_rekomendasi"] for t in proses["tereliminasi"]]
        self.assertNotIn("R01", layak)
        self.assertEqual(tereliminasi, ["R01"])
        self.assertIn("JASO MB", proses["tereliminasi"][0]["alasan"])
        self.assertEqual(proses["peringkat"][0]["peringkat"], 1)
        self.assertIn("Kandidat tidak memenuhi spesifikasi", proses["log_proses"])

    def test_tidak_ada_kandidat_layak(self):
        basis = muat_basis()
        for r in basis["rekomendasi"]:
            r["spesifikasi_jaso"] = ["MA"]
        proses = inferensi.proses_konsultasi(basis, "F02", {"F04": 1.0, "F07": 1.0})
        self.assertEqual(proses["peringkat"], [])
        self.assertIn("belum dapat memberikan rekomendasi", proses["kesimpulan"])
        self.assertIn("buku manual", proses["kesimpulan"])


class TestTanpaAturanCocok(unittest.TestCase):
    def test_tidak_ada_rekomendasi_palsu(self):
        basis = muat_basis()
        basis["aturan"] = [a for a in basis["aturan"] if "F06" not in a["kondisi"]]
        proses = inferensi.proses_konsultasi(basis, "F03", {"F06": 1.0})
        self.assertEqual(proses["aturan_cocok"], [])
        self.assertEqual(proses["peringkat"], [])
        self.assertEqual(len(proses["tanpa_evidence"]), 3)
        self.assertIn("belum dapat memberikan rekomendasi", proses["kesimpulan"])


class TestPremisMajemuk(unittest.TestCase):
    def basis_dengan(self, aturan):
        basis = muat_basis()
        basis["aturan"] = [aturan]
        return basis

    def test_and_memakai_minimum(self):
        basis = self.basis_dengan({"id": "X1", "kondisi": ["F05", "F10"], "operator": "AND",
                                   "then": "R01", "cf_pakar": 0.5})
        proses = inferensi.proses_konsultasi(basis, "F01", {"F05": 0.6, "F10": 0.4})
        self.assertAlmostEqual(proses["aturan_cocok"][0]["cf_user"], 0.4)
        self.assertAlmostEqual(proses["peringkat"][0]["cf_akhir"], 0.2)
        self.assertIn("CF(E) = min(", proses["log_proses"])

    def test_and_tidak_aktif_jika_satu_kondisi_hilang(self):
        basis = self.basis_dengan({"id": "X1", "kondisi": ["F05", "F10"], "operator": "AND",
                                   "then": "R01", "cf_pakar": 0.5})
        proses = inferensi.proses_konsultasi(basis, "F01", {"F05": 0.6, "F08": 0.4})
        self.assertEqual(proses["aturan_cocok"], [])

    def test_or_memakai_maksimum_kondisi_yang_ada(self):
        basis = self.basis_dengan({"id": "X1", "kondisi": ["F08", "F09", "F10"],
                                   "operator": "OR", "then": "R03", "cf_pakar": 0.5})
        proses = inferensi.proses_konsultasi(basis, "F01",
                                             {"F04": 1.0, "F08": 0.4, "F10": 0.8})
        self.assertAlmostEqual(proses["aturan_cocok"][0]["cf_user"], 0.8)
        self.assertAlmostEqual(proses["peringkat"][0]["cf_akhir"], 0.4)

    def test_basis_tidak_diubah_oleh_inferensi(self):
        basis = muat_basis()
        salinan = copy.deepcopy(basis)
        inferensi.proses_konsultasi(basis, MOTOR_WAJIB, EVIDENCE_WAJIB)
        self.assertEqual(basis, salinan)


class TestKombinasiBanyakEvidence(unittest.TestCase):
    def test_tiga_evidence_satu_hipotesis(self):
        # R02: A01 0,6x0,4=0,24 ; A02 0,4x0,6=0,24 ; A11 0,8x0,6=0,48
        # 0,24 + 0,24x0,76 = 0,4224 ; 0,4224 + 0,48x0,5776 = 0,699648
        proses = inferensi.proses_konsultasi(muat_basis(), "F03",
                                             {"F05": 0.6, "F10": 0.4, "F09": 0.8})
        cf = {p["id_rekomendasi"]: p["cf_akhir"] for p in proses["peringkat"]}
        self.assertAlmostEqual(cf["R02"], 0.699648)
        self.assertEqual([l["aturan"] for l in proses["kombinasi"]["R02"]], ["A01", "A02", "A11"])

    def test_balap_sintetis_cf_yakin(self):
        # A07: CF pakar 0,8 (Yakin) x CF user 1,0 = 0,8
        proses = inferensi.proses_konsultasi(muat_basis(), "F03", {"F06": 1.0})
        self.assertEqual(proses["peringkat"][0]["id_rekomendasi"], "R03")
        self.assertAlmostEqual(proses["peringkat"][0]["cf_akhir"], 0.8)
        self.assertEqual(inferensi.format_persen(proses["peringkat"][0]["cf_akhir"]), "80,00%")

    def test_bebek_butuh_ma_atau_ma2(self):
        proses = inferensi.proses_konsultasi(muat_basis(), "F01", {"F04": 1.0})
        self.assertEqual(proses["spesifikasi"]["dibutuhkan"], ["MA", "MA2"])


class TestFormatHasil(unittest.TestCase):
    def test_status_success(self):
        hasil = inferensi.jalankan_konsultasi(muat_basis(), MOTOR_WAJIB, EVIDENCE_WAJIB)
        self.assertEqual(hasil["status"], "success")
        for kunci in ("spesifikasi", "peringkat", "log_proses", "kesimpulan",
                      "versi_pengetahuan"):
            self.assertIn(kunci, hasil)

    def test_status_error_tanpa_exception(self):
        hasil = inferensi.jalankan_konsultasi(muat_basis(), "F04", EVIDENCE_WAJIB)
        self.assertEqual(hasil["status"], "error")
        self.assertIn("bukan faktor jenis motor", hasil["pesan"])

    def test_basis_tidak_valid_menjadi_error(self):
        basis = muat_basis()
        basis["aturan"][0]["cf_pakar"] = 1.5
        hasil = inferensi.jalankan_konsultasi(basis, MOTOR_WAJIB, EVIDENCE_WAJIB)
        self.assertEqual(hasil["status"], "error")

    def test_kesimpulan_memuat_alasan(self):
        proses = inferensi.proses_konsultasi(muat_basis(), MOTOR_WAJIB, EVIDENCE_WAJIB)
        self.assertIn("Alasan", proses["kesimpulan"])
        self.assertIn("A03", proses["kesimpulan"])
        self.assertIn("A04", proses["kesimpulan"])


class TestStatusValidasiPakar(unittest.TestCase):
    def test_data_contoh_memunculkan_peringatan(self):
        proses = inferensi.proses_konsultasi(muat_basis(), MOTOR_WAJIB, EVIDENCE_WAJIB)
        teks = " ".join(proses["peringatan_validasi"])
        self.assertIn("A01, A02, A03, A04", teks)
        self.assertIn("Spesifikasi JASO", teks)
        self.assertIn("[belum divalidasi]", proses["log_proses"])
        self.assertIn("Peringatan", proses["kesimpulan"])

    def test_data_tervalidasi_tanpa_peringatan(self):
        basis = muat_basis()
        for item in basis["aturan"] + basis["rekomendasi"]:
            item["status_validasi"] = "tervalidasi"
        proses = inferensi.proses_konsultasi(basis, MOTOR_WAJIB, EVIDENCE_WAJIB)
        self.assertEqual(proses["peringatan_validasi"], [])
        self.assertNotIn("[belum divalidasi]", proses["log_proses"])
        # Status validasi tidak mengubah nilai CF.
        self.assertAlmostEqual(proses["peringkat"][0]["cf_akhir"], 0.6048)


if __name__ == "__main__":
    unittest.main()
