"""Uji GUI (navigasi, reset, validasi form, jendela hasil, riwayat, login admin, CRUD).

Tes ini dilewati otomatis bila tkinter tidak tersedia atau tidak ada layar
(mis. server tanpa display). Di Linux tanpa layar jalankan dengan:
    xvfb-run -a python -m unittest tests.test_gui -v
Semua file data diarahkan ke folder sementara sehingga data asli tidak berubah.
"""

import os
import shutil
import sys
import tempfile
import unittest

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AKAR)

import config  # noqa: E402
import data_manager  # noqa: E402

try:
    import tkinter as tk
    from tkinter import messagebox, simpledialog
    _akar_uji = tk.Tk()
    _akar_uji.destroy()
    import app_tkinter  # noqa: E402
    ALASAN_LEWAT = None
except Exception as galat:  # tkinter tidak terpasang atau tidak ada layar
    ALASAN_LEWAT = f"GUI tidak dapat dijalankan: {galat}"


@unittest.skipIf(ALASAN_LEWAT, ALASAN_LEWAT or "")
class TestGui(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path_asli = (config.PATH_KNOWLEDGE_BASE, config.PATH_RIWAYAT,
                          config.PATH_ADMIN_CONFIG)
        config.PATH_KNOWLEDGE_BASE = os.path.join(self.folder, "knowledge_base.json")
        config.PATH_RIWAYAT = os.path.join(self.folder, "riwayat_konsultasi.json")
        config.PATH_ADMIN_CONFIG = os.path.join(self.folder, "admin_config.json")
        shutil.copy(self.path_asli[0], config.PATH_KNOWLEDGE_BASE)

        # Dialog diganti agar tes berjalan tanpa interaksi.
        self.pesan, self.jawab_yesno, self.jawab_pw = [], [], []
        self.dialog_asli = {n: getattr(messagebox, n)
                            for n in ("showinfo", "showwarning", "showerror", "askyesno")}
        self.askstring_asli = simpledialog.askstring
        for nama in ("showinfo", "showwarning", "showerror"):
            setattr(messagebox, nama,
                    lambda judul, isi, _n=nama, **k: self.pesan.append((_n, judul, isi)))
        messagebox.askyesno = lambda *a, **k: self.jawab_yesno.pop(0) if self.jawab_yesno else True
        simpledialog.askstring = lambda *a, **k: self.jawab_pw.pop(0) if self.jawab_pw else None

        data_manager.load_riwayat()
        self.app = app_tkinter.App(data_manager.load_knowledge_base())
        self.app.update()
        self.k = self.app.konsultasi_tab

    def tearDown(self):
        self.app.destroy()
        for nama, fungsi in self.dialog_asli.items():
            setattr(messagebox, nama, fungsi)
        simpledialog.askstring = self.askstring_asli
        (config.PATH_KNOWLEDGE_BASE, config.PATH_RIWAYAT,
         config.PATH_ADMIN_CONFIG) = self.path_asli
        shutil.rmtree(self.folder, ignore_errors=True)

    # ---- Bantuan --------------------------------------------------------
    @staticmethod
    def pilihan(label):
        return next(t for t in app_tkinter.PILIHAN_KEYAKINAN if t.startswith(label + " ("))

    def isi_kasus_wajib(self):
        k = self.k
        k.var_nama.set("Andi")
        k.var_no_hp.set("+6281234567890")
        k.var_merek.set("Yamaha R15")
        k.var_motor.set("F03")
        k.var_intensitas.set("F05")
        k.var_keyakinan_intensitas.set(self.pilihan("Cukup Yakin"))
        k.kondisi["F10"]["var"].set(True)
        k._on_kondisi("F10")
        k.kondisi["F10"]["var_keyakinan"].set(self.pilihan("Kurang Yakin"))

    def pilih_tab_selesai(self):
        """Proses event pergantian tab dan pemeriksaan akses (after_idle)."""
        for _ in range(3):
            self.app.update()

    def jendela(self, kelas):
        return [w for w in self.app.winfo_children() if isinstance(w, kelas)]

    # ---- Tes ------------------------------------------------------------
    def test_navigasi_antartab(self):
        for tab in (self.app.riwayat_tab, self.app.info_tab, self.app.konsultasi_tab):
            self.app.notebook.select(tab)
            self.pilih_tab_selesai()
            self.assertEqual(self.app.notebook.select(), str(tab))

    def test_validasi_form_kosong(self):
        self.k._jalankan()
        self.assertEqual(self.pesan[-1][0], "showwarning")
        self.assertIn("Nama Customer wajib", self.pesan[-1][2])
        self.assertEqual(data_manager.load_riwayat(), [])

    def test_normal_eksklusif_otomatis_dilepas(self):
        k = self.k
        k.kondisi["F08"]["var"].set(True)
        k._on_kondisi("F08")
        self.assertEqual(k.kondisi["F08"]["combo"].winfo_manager(), "pack")
        k.kondisi["F07"]["var"].set(True)
        k._on_kondisi("F07")
        self.assertFalse(k.kondisi["F08"]["var"].get())
        self.assertEqual(k.kondisi["F08"]["combo"].winfo_manager(), "")
        k.kondisi["F09"]["var"].set(True)
        k._on_kondisi("F09")
        self.assertFalse(k.kondisi["F07"]["var"].get())

    def test_konsultasi_hasil_dan_riwayat(self):
        self.isi_kasus_wajib()
        self.k._jalankan()
        self.app.update()
        self.assertEqual(self.pesan, [])
        self.assertEqual(len(self.jendela(app_tkinter.HasilKonsultasiWindow)), 1)
        self.assertIn("60,48%", self.k.text_log.get("1.0", "end"))
        riwayat = data_manager.load_riwayat()
        self.assertEqual(len(riwayat), 1)
        self.assertEqual(riwayat[0]["customer"]["no_hp"], "081234567890")
        self.assertEqual(len(self.app.riwayat_tab.tree.get_children()), 1)

    def test_reset_form(self):
        self.isi_kasus_wajib()
        self.k.reset_form()
        self.assertEqual(self.k.var_nama.get(), "")
        self.assertFalse(self.k.var_motor.get())
        self.assertFalse(any(d["var"].get() for d in self.k.kondisi.values()))

    def test_login_admin_dan_crud(self):
        # Tanpa login, operasi admin ditolak.
        self.assertFalse(self.app.ubah_basis(lambda b: None, "x"))
        # Buat password lalu buka tab.
        self.jawab_yesno[:] = [True]
        self.jawab_pw[:] = ["admin123", "admin123"]
        self.app.notebook.select(self.app.kelola_tab)
        self.pilih_tab_selesai()
        self.assertTrue(self.app.admin_aktif)
        with open(config.PATH_ADMIN_CONFIG, encoding="utf-8") as berkas:
            self.assertNotIn("admin123", berkas.read())
        # Password salah ditolak.
        self.app.kunci_admin()
        self.app.notebook.select(self.app.info_tab)
        self.app.update()
        self.jawab_pw[:] = ["salah"]
        self.app.notebook.select(self.app.kelola_tab)
        self.pilih_tab_selesai()
        self.assertFalse(self.app.admin_aktif)
        self.jawab_pw[:] = ["admin123"]
        self.app.notebook.select(self.app.kelola_tab)
        self.pilih_tab_selesai()
        self.assertTrue(self.app.admin_aktif)

        _, _, panel = [p for p, _ in self.app.kelola_tab.panel]
        # CF di luar rentang ditolak.
        panel.bersihkan()
        panel.var_id.set("A13")
        panel.list_kondisi.selection_set(panel._id_kondisi.index("F06"))
        panel.var_then.set("R02 Oli Semi-sintetis")
        panel.var_cf.set("1,5")
        panel.tambah()
        self.assertFalse(any(a["id"] == "A13" for a in self.app.basis["aturan"]))
        # Tambah, edit, hapus aturan valid.
        panel.var_cf.set("0,5")
        panel.tambah()
        basis = data_manager.load_knowledge_base()
        self.assertEqual(basis["versi"], "1.1")
        self.assertEqual(next(a for a in basis["aturan"] if a["id"] == "A13")["status_validasi"],
                         config.STATUS_BELUM_VALID)
        panel.tree.selection_set("A13")
        panel._on_pilih()
        panel.var_status.set(config.STATUS_TERVALIDASI)
        panel.ubah()
        aturan = next(a for a in self.app.basis["aturan"] if a["id"] == "A13")
        self.assertEqual(aturan["status_validasi"], config.STATUS_TERVALIDASI)
        self.assertIn("IF Balap THEN Oli Semi-sintetis CF_pakar = 0,5",
                      panel.tree.item("A13", "values")[1])
        # CF pakar memakai skala keyakinan yang sama dengan CF user.
        panel.var_cf.set(self.pilihan("Yakin"))
        panel.ubah()
        aturan = next(a for a in self.app.basis["aturan"] if a["id"] == "A13")
        self.assertEqual(aturan["cf_pakar"], 0.8)
        panel.tree.selection_set("A01")
        panel._on_pilih()
        self.assertEqual(panel.var_cf.get(), "Kurang Yakin (0,4)")
        panel.tree.selection_set("A13")
        panel._on_pilih()
        self.jawab_yesno[:] = [True]
        panel.hapus()
        self.assertFalse(any(a["id"] == "A13" for a in self.app.basis["aturan"]))


if __name__ == "__main__":
    unittest.main()
