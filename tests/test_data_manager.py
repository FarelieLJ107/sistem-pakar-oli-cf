"""Unit test penyimpanan JSON, riwayat, versi basis pengetahuan, dan password admin."""

import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AKAR)

import config  # noqa: E402
import data_manager  # noqa: E402
import inferensi  # noqa: E402
from data_manager import DataError  # noqa: E402


class DenganFolderSementara(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path_riwayat = os.path.join(self.folder, "riwayat_konsultasi.json")
        self.path_kb = os.path.join(self.folder, "knowledge_base.json")
        self.path_admin = os.path.join(self.folder, "admin_config.json")
        shutil.copy(config.PATH_KNOWLEDGE_BASE, self.path_kb)

    def tearDown(self):
        shutil.rmtree(self.folder)

    def isi_file(self, path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def record(self, id_konsultasi, waktu=None):
        basis = data_manager.load_knowledge_base(self.path_kb)
        proses = inferensi.proses_konsultasi(basis, "F03", {"F05": 0.6, "F10": 0.4})
        customer = {"nama": "Andi", "no_hp": "081234567890", "merek_tipe_motor": "Yamaha R15"}
        return data_manager.buat_record_riwayat(
            id_konsultasi, waktu or datetime(2026, 12, 9, 18, 30), customer, proses)


class TestRiwayat(DenganFolderSementara):
    def test_file_belum_ada_dibuat_default(self):
        self.assertEqual(data_manager.load_riwayat(self.path_riwayat), [])
        self.assertEqual(json.loads(self.isi_file(self.path_riwayat)), {"riwayat": []})

    def test_json_rusak_tidak_ditimpa(self):
        with open(self.path_riwayat, "w", encoding="utf-8") as f:
            f.write('{"riwayat": [ {')
        sebelum = self.isi_file(self.path_riwayat)
        with self.assertRaises(DataError):
            data_manager.load_riwayat(self.path_riwayat)
        with self.assertRaises(DataError):
            data_manager.tambah_riwayat(self.record("KNS-20261209-001"), self.path_riwayat)
        self.assertEqual(self.isi_file(self.path_riwayat), sebelum)

    def test_struktur_salah_ditolak(self):
        with open(self.path_riwayat, "w", encoding="utf-8") as f:
            json.dump([1, 2], f)
        with self.assertRaises(DataError):
            data_manager.load_riwayat(self.path_riwayat)

    def test_tambah_dan_hapus_hanya_record_terpilih(self):
        for i in (1, 2, 3):
            data_manager.tambah_riwayat(self.record(f"KNS-20261209-00{i}"), self.path_riwayat)
        data_manager.hapus_riwayat("KNS-20261209-002", self.path_riwayat)
        ids = [r["id"] for r in data_manager.load_riwayat(self.path_riwayat)]
        self.assertEqual(ids, ["KNS-20261209-001", "KNS-20261209-003"])
        with self.assertRaises(DataError):
            data_manager.hapus_riwayat("KNS-20261209-002", self.path_riwayat)

    def test_id_ganda_ditolak(self):
        data_manager.tambah_riwayat(self.record("KNS-20261209-001"), self.path_riwayat)
        with self.assertRaises(DataError):
            data_manager.tambah_riwayat(self.record("KNS-20261209-001"), self.path_riwayat)

    def test_generate_id(self):
        waktu = datetime(2026, 12, 9, 10, 0)
        self.assertEqual(data_manager.generate_id_konsultasi([], waktu), "KNS-20261209-001")
        riwayat = [{"id": "KNS-20261209-001"}, {"id": "KNS-20261209-007"},
                   {"id": "KNS-20261208-020"}]
        self.assertEqual(data_manager.generate_id_konsultasi(riwayat, waktu), "KNS-20261209-008")
        self.assertEqual(data_manager.generate_id_konsultasi(riwayat, datetime(2026, 12, 10)),
                         "KNS-20261210-001")

    def test_record_berisi_snapshot(self):
        record = self.record("KNS-20261209-001")
        self.assertEqual(record["tanggal"], "2026-12-09 18:30:00")
        self.assertEqual(record["versi_pengetahuan"], "1.0")
        self.assertEqual(record["input"]["jenis_motor"], "Sport")
        self.assertEqual(record["input"]["cf_jenis_motor"], 1.0)
        self.assertEqual(record["input"]["intensitas"]["cf_user"], 0.6)
        self.assertEqual(record["input"]["intensitas"]["nilai"], "Jarak jauh")
        self.assertTrue(record["hasil"]["peringatan_validasi"])
        self.assertEqual(record["hasil"]["spesifikasi"], "JASO MA atau JASO MA2")
        self.assertAlmostEqual(record["hasil"]["peringkat"][0]["cf_akhir"], 0.6048)
        self.assertIn("[7] KESIMPULAN", record["penjelasan"]["log_proses"])
        json.dumps(record)  # harus dapat disimpan sebagai JSON

    def test_daftar_intensitas_format_lama_dan_baru(self):
        lama = {"intensitas": [{"nilai": "Harian", "cf_user": 0.8}]}
        baru = {"intensitas": {"nilai": "Harian", "cf_user": 0.8}}
        self.assertEqual(data_manager.daftar_intensitas(lama), lama["intensitas"])
        self.assertEqual(data_manager.daftar_intensitas(baru), [baru["intensitas"]])
        self.assertEqual(data_manager.daftar_intensitas({}), [])

    def test_tidak_ada_file_sementara_tersisa(self):
        data_manager.tambah_riwayat(self.record("KNS-20261209-001"), self.path_riwayat)
        sisa = [n for n in os.listdir(self.folder) if n.startswith(".tmp_")]
        self.assertEqual(sisa, [])


class TestBasisPengetahuan(DenganFolderSementara):
    def test_naikkan_versi(self):
        self.assertEqual(data_manager.naikkan_versi("1.0"), "1.1")
        self.assertEqual(data_manager.naikkan_versi("1.9"), "1.10")
        with self.assertRaises(DataError):
            data_manager.naikkan_versi("abc")

    def test_simpan_menaikkan_versi(self):
        basis = data_manager.load_knowledge_base(self.path_kb)
        basis["aturan"][0]["cf_pakar"] = 0.5
        baru = data_manager.save_knowledge_base(basis, self.path_kb)
        self.assertEqual(baru["versi"], "1.1")
        self.assertEqual(data_manager.load_knowledge_base(self.path_kb)["versi"], "1.1")

    def test_basis_tidak_valid_tidak_disimpan(self):
        sebelum = self.isi_file(self.path_kb)
        basis = data_manager.load_knowledge_base(self.path_kb)
        basis["aturan"][0]["cf_pakar"] = 2
        with self.assertRaises(DataError):
            data_manager.save_knowledge_base(basis, self.path_kb)
        self.assertEqual(self.isi_file(self.path_kb), sebelum)

    def test_riwayat_lama_tidak_berubah_setelah_basis_diubah(self):
        data_manager.tambah_riwayat(self.record("KNS-20261209-001"), self.path_riwayat)
        sebelum = data_manager.load_riwayat(self.path_riwayat)
        basis = data_manager.load_knowledge_base(self.path_kb)
        basis["aturan"][2]["cf_pakar"] = 0.1
        data_manager.save_knowledge_base(basis, self.path_kb)
        self.assertEqual(data_manager.load_riwayat(self.path_riwayat), sebelum)

    def test_file_basis_tidak_ada(self):
        with self.assertRaises(DataError):
            data_manager.load_knowledge_base(os.path.join(self.folder, "tidak_ada.json"))


class TestPasswordAdmin(DenganFolderSementara):
    def test_belum_ada_password(self):
        self.assertIsNone(data_manager.load_admin_config(self.path_admin))

    def test_simpan_dan_verifikasi(self):
        data_manager.simpan_password_admin("rahasia123", self.path_admin)
        isi = self.isi_file(self.path_admin)
        self.assertNotIn("rahasia123", isi)
        cfg = data_manager.load_admin_config(self.path_admin)
        self.assertTrue(data_manager.verifikasi_password("rahasia123", cfg["password"]))
        self.assertFalse(data_manager.verifikasi_password("salah", cfg["password"]))

    def test_salt_berbeda(self):
        a = data_manager.buat_hash_password("sama", iterasi=1000)
        b = data_manager.buat_hash_password("sama", iterasi=1000)
        self.assertNotEqual(a["salt"], b["salt"])
        self.assertNotEqual(a["hash"], b["hash"])

    def test_password_terlalu_pendek(self):
        with self.assertRaises(ValueError):
            data_manager.simpan_password_admin("123", self.path_admin)

    def test_hash_rusak_tidak_lolos(self):
        self.assertFalse(data_manager.verifikasi_password("x", {"algoritma": "md5"}))
        self.assertFalse(data_manager.verifikasi_password("x", {}))


if __name__ == "__main__":
    unittest.main()
