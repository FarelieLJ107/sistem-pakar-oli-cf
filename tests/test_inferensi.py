"""Unit test mesin inferensi Certainty Factor (kasus uji wajib SPESIFIKASI bagian 2)."""

import json
import os
import sys
import unittest

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AKAR)

import inferensi  # noqa: E402

PATH_BASIS = os.path.join(AKAR, "data", "basis_pengetahuan.json")

# Fakta kasus uji wajib: Sport (1,0), Jarak jauh (0,6), Cepat panas (0,4).
FAKTA_WAJIB = {"F03": 1.0, "F05": 0.6, "F10": 0.4}


def muat_basis():
    with open(PATH_BASIS, encoding="utf-8") as berkas:
        return json.load(berkas)


def basis_ilustrasi():
    """Basis pengetahuan berisi aturan A01-A06 saja (ilustrasi BAB 5)."""
    basis = muat_basis()
    basis["aturan"] = [a for a in basis["aturan"] if a["id"] in {f"A0{i}" for i in range(1, 7)}]
    return basis


class TestRumusDasar(unittest.TestCase):
    def test_cf_he(self):
        self.assertAlmostEqual(inferensi.hitung_cf_he(0.8, 0.6), 0.48)

    def test_kombinasi(self):
        self.assertAlmostEqual(inferensi.kombinasi_cf(0.8, 0.48), 0.896)

    def test_format_persen(self):
        self.assertEqual(inferensi.format_persen(0.92096), "92,10%")
        self.assertEqual(inferensi.format_persen(0.76896), "76,90%")
        self.assertEqual(inferensi.format_persen(1.0), "100,00%")

    def test_cf_di_luar_rentang_ditolak(self):
        with self.assertRaises(ValueError):
            inferensi.hitung_cf_he(1.2, 0.5)
        with self.assertRaises(ValueError):
            inferensi.hitung_cf_he(0.5, -0.1)


class TestKasusUjiWajib(unittest.TestCase):
    def setUp(self):
        self.keluaran = inferensi.jalankan_inferensi(basis_ilustrasi(), FAKTA_WAJIB)
        self.hasil = {h["id_rekomendasi"]: h for h in self.keluaran["hasil"]}

    def _langkah_kombinasi(self, id_rek):
        """Rekonstruksi CF bertahap dari aturan terpakai untuk satu rekomendasi."""
        tahap = []
        for aturan in self.keluaran["aturan_terpakai"]:
            if aturan["id_rekomendasi"] != id_rek:
                continue
            if not tahap:
                tahap.append(aturan["cf_hasil"])
            else:
                tahap.append(inferensi.kombinasi_cf(tahap[-1], aturan["cf_hasil"]))
        return tahap

    def test_r03_sintetis(self):
        tahap = self._langkah_kombinasi("R03")
        for aktual, harapan in zip(tahap, [0.80, 0.8960, 0.92096]):
            self.assertAlmostEqual(aktual, harapan, places=10)
        self.assertEqual(len(tahap), 3)
        self.assertAlmostEqual(self.hasil["R03"]["cf_akhir"], 0.92096, places=10)
        self.assertEqual(inferensi.format_persen(self.hasil["R03"]["cf_akhir"]), "92,10%")

    def test_r02_semi_sintetis(self):
        tahap = self._langkah_kombinasi("R02")
        for aktual, harapan in zip(tahap, [0.60, 0.6960, 0.76896]):
            self.assertAlmostEqual(aktual, harapan, places=10)
        self.assertEqual(len(tahap), 3)
        self.assertAlmostEqual(self.hasil["R02"]["cf_akhir"], 0.76896, places=10)
        self.assertEqual(inferensi.format_persen(self.hasil["R02"]["cf_akhir"]), "76,90%")

    def test_ranking(self):
        urutan = [h["id_rekomendasi"] for h in self.keluaran["hasil"]]
        self.assertEqual(urutan, ["R03", "R02"])

    def test_spesifikasi_sport(self):
        self.assertEqual(self.keluaran["spesifikasi"], "JASO MA2")
        self.assertEqual(self.keluaran["hasil"][0]["spesifikasi"], "JASO MA2")

    def test_aturan_terpakai(self):
        ids = [a["id"] for a in self.keluaran["aturan_terpakai"]]
        self.assertEqual(ids, ["A01", "A02", "A03", "A04", "A05", "A06"])
        a05 = next(a for a in self.keluaran["aturan_terpakai"] if a["id"] == "A05")
        self.assertEqual(a05["cf_pakar"], 0.8)
        self.assertEqual(a05["cf_user"], 0.6)
        self.assertAlmostEqual(a05["cf_hasil"], 0.48)

    def test_langkah_penjelasan_tersedia(self):
        teks = "\n".join(self.keluaran["langkah"])
        self.assertIn("A04", teks)
        self.assertIn("Oli Sintetis JASO MA2 - 92,10%", teks)

    def test_basis_lengkap_memberi_hasil_sama(self):
        """Aturan contoh tambahan tidak boleh mengubah hasil kasus uji wajib."""
        keluaran = inferensi.jalankan_inferensi(muat_basis(), FAKTA_WAJIB)
        hasil = {h["id_rekomendasi"]: h["cf_akhir"] for h in keluaran["hasil"]}
        self.assertAlmostEqual(hasil["R03"], 0.92096, places=10)
        self.assertAlmostEqual(hasil["R02"], 0.76896, places=10)
        self.assertEqual(keluaran["hasil"][0]["id_rekomendasi"], "R03")


class TestValidasiInferensi(unittest.TestCase):
    def test_faktor_tidak_dikenal(self):
        with self.assertRaises(ValueError):
            inferensi.jalankan_inferensi(muat_basis(), {"F99": 1.0})

    def test_tanpa_aturan_terpicu(self):
        basis = basis_ilustrasi()
        keluaran = inferensi.jalankan_inferensi(basis, {"F01": 1.0})
        self.assertEqual(keluaran["hasil"], [])
        self.assertEqual(keluaran["spesifikasi"], "JASO MA")

    def test_fakta_berupa_daftar_pasangan(self):
        keluaran = inferensi.jalankan_inferensi(basis_ilustrasi(), list(FAKTA_WAJIB.items()))
        self.assertAlmostEqual(keluaran["hasil"][0]["cf_akhir"], 0.92096, places=10)


class TestBasisPengetahuan(unittest.TestCase):
    def test_metadata_nilai_contoh(self):
        self.assertEqual(muat_basis()["metadata"]["keterangan"], "nilai contoh")

    def test_relasi_dan_rentang_aturan(self):
        basis = muat_basis()
        id_faktor = {f["id"] for f in basis["faktor"]}
        id_rek = {r["id"] for r in basis["rekomendasi"]}
        for aturan in basis["aturan"]:
            self.assertIn(aturan["id_faktor"], id_faktor, aturan["id"])
            self.assertIn(aturan["id_rekomendasi"], id_rek, aturan["id"])
            self.assertTrue(0 <= aturan["cf_pakar"] <= 1, aturan["id"])


if __name__ == "__main__":
    unittest.main()
