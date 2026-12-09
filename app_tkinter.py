"""Antarmuka desktop (Tkinter/ttk) Sistem Pakar Rekomendasi Oli Sepeda Motor.

Kelas:
    App                    : jendela utama sekaligus controller; seluruh
                             komunikasi antartab melalui App.
    KonsultasiTab          : form faktor + data customer + hasil konsultasi.
    HasilKonsultasiWindow  : pop-up hasil (tk.Toplevel 560x680).
    RiwayatTab             : daftar riwayat (ttk.Treeview), detail, hapus.
    InfoOliTab             : informasi oli (tk.Text read-only).
    KelolaPengetahuanTab   : pengelolaan basis pengetahuan (khusus admin).

Alur konsultasi:
    KonsultasiTab -> App -> validasi.py -> inferensi.py -> data_manager.py
    -> HasilKonsultasiWindow -> RiwayatTab.refresh_data()
"""

import copy
import sys
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, simpledialog, ttk

import config
import data_manager
import inferensi
import validasi
from data_manager import DataError
from validasi import ValidasiError


# ===========================================================================
# Tema dan widget bantu
# ===========================================================================
def terapkan_tema(root):
    """Terapkan tema Dark Black + Cyan berbasis ttk 'clam'."""
    root.configure(bg=config.BG)
    # Daftar dropdown Combobox adalah widget Tk klasik, diatur lewat option database.
    root.option_add("*TCombobox*Listbox.background", config.INPUT)
    root.option_add("*TCombobox*Listbox.foreground", config.TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", config.CYAN)
    root.option_add("*TCombobox*Listbox.selectForeground", config.DARK_TEXT)

    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(
        ".", background=config.BG, foreground=config.TEXT, fieldbackground=config.INPUT,
        bordercolor=config.BORDER, lightcolor=config.PANEL, darkcolor=config.PANEL,
        troughcolor=config.INPUT, font=config.FONT, selectbackground=config.SELEKSI,
        selectforeground=config.TEXT, insertcolor=config.TEXT, focuscolor=config.CYAN,
    )
    s.configure("TFrame", background=config.BG)
    s.configure("Panel.TFrame", background=config.PANEL)
    s.configure("TLabel", background=config.BG, foreground=config.TEXT)
    s.configure("Panel.TLabel", background=config.PANEL, foreground=config.TEXT)
    s.configure("Muted.TLabel", background=config.PANEL, foreground=config.MUTED,
                font=config.FONT_KECIL)
    s.configure("Judul.TLabel", background=config.PANEL, foreground=config.CYAN,
                font=config.FONT_JUDUL)
    s.configure("Sub.TLabel", background=config.PANEL, foreground=config.CYAN,
                font=config.FONT_TEBAL)
    s.configure("Bold.TLabel", background=config.PANEL, foreground=config.TEXT,
                font=config.FONT_TEBAL)
    s.configure("Danger.TLabel", background=config.PANEL, foreground=config.DANGER)
    s.configure("TLabelframe", background=config.PANEL, bordercolor=config.BORDER,
                relief="solid", borderwidth=1)
    s.configure("TLabelframe.Label", background=config.PANEL, foreground=config.CYAN,
                font=config.FONT_TEBAL)

    s.configure("TNotebook", background=config.BG, borderwidth=0, tabmargins=(4, 4, 4, 0))
    s.configure("TNotebook.Tab", background=config.PANEL, foreground=config.MUTED,
                padding=(14, 6), bordercolor=config.BORDER)
    s.map("TNotebook.Tab",
          background=[("selected", config.CYAN), ("active", config.BORDER)],
          foreground=[("selected", config.DARK_TEXT), ("active", config.TEXT)])
    s.configure("Inner.TNotebook", background=config.PANEL)

    s.configure("TButton", background=config.PANEL, foreground=config.TEXT,
                bordercolor=config.BORDER, padding=(12, 5))
    s.map("TButton",
          background=[("disabled", config.PANEL), ("pressed", config.BORDER),
                      ("active", config.BORDER)],
          foreground=[("disabled", config.MUTED)])
    s.configure("Primary.TButton", background=config.CYAN, foreground=config.DARK_TEXT,
                font=config.FONT_TEBAL, bordercolor=config.CYAN)
    s.map("Primary.TButton",
          background=[("disabled", config.BORDER), ("pressed", config.CYAN_HOVER),
                      ("active", config.CYAN_HOVER)],
          foreground=[("disabled", config.MUTED), ("active", config.DARK_TEXT)])
    s.configure("Danger.TButton", background=config.DANGER, foreground=config.DARK_TEXT,
                bordercolor=config.DANGER)
    s.map("Danger.TButton",
          background=[("pressed", config.DANGER_HOVER), ("active", config.DANGER_HOVER)],
          foreground=[("active", config.DARK_TEXT)])

    for nama in ("TRadiobutton", "TCheckbutton"):
        s.configure(nama, background=config.PANEL, foreground=config.TEXT,
                    indicatorbackground=config.INPUT, indicatorforeground=config.CYAN,
                    upperbordercolor=config.BORDER, lowerbordercolor=config.BORDER)
        s.map(nama,
              background=[("active", config.PANEL)],
              foreground=[("disabled", config.MUTED), ("active", config.CYAN)],
              indicatorbackground=[("selected", config.INPUT), ("pressed", config.BORDER)])

    s.configure("TCombobox", fieldbackground=config.INPUT, background=config.PANEL,
                foreground=config.TEXT, arrowcolor=config.CYAN, bordercolor=config.BORDER)
    s.map("TCombobox",
          fieldbackground=[("readonly", config.INPUT), ("disabled", config.PANEL)],
          foreground=[("readonly", config.TEXT), ("disabled", config.MUTED)],
          selectbackground=[("readonly", config.INPUT)],
          selectforeground=[("readonly", config.TEXT)])
    s.configure("TEntry", fieldbackground=config.INPUT, foreground=config.TEXT,
                bordercolor=config.BORDER, insertcolor=config.TEXT)
    s.map("TEntry", fieldbackground=[("disabled", config.PANEL), ("readonly", config.PANEL)],
          foreground=[("disabled", config.MUTED)], bordercolor=[("focus", config.CYAN)])

    s.configure("Treeview", background=config.INPUT, fieldbackground=config.INPUT,
                foreground=config.TEXT, rowheight=26, bordercolor=config.BORDER)
    s.map("Treeview", background=[("selected", config.SELEKSI)],
          foreground=[("selected", config.TEXT)])
    s.configure("Treeview.Heading", background=config.PANEL, foreground=config.CYAN,
                font=config.FONT_TEBAL, bordercolor=config.BORDER, relief="flat")
    s.map("Treeview.Heading", background=[("active", config.BORDER)])

    s.configure("Cyan.Horizontal.TProgressbar", troughcolor=config.INPUT,
                background=config.CYAN, bordercolor=config.BORDER,
                lightcolor=config.CYAN, darkcolor=config.CYAN)
    for nama in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
        s.configure(nama, background=config.PANEL, troughcolor=config.INPUT,
                    arrowcolor=config.CYAN, bordercolor=config.BORDER)
        s.map(nama, background=[("active", config.BORDER)])


def buat_text(parent, tinggi=10, mono=False, lebar=40):
    """Buat tk.Text read-only + Scrollbar vertikal. Mengembalikan (frame, text)."""
    bingkai = ttk.Frame(parent, style="Panel.TFrame")
    teks = tk.Text(
        bingkai, height=tinggi, width=lebar, wrap="word", bg=config.INPUT, fg=config.TEXT,
        insertbackground=config.TEXT, relief="flat", padx=8, pady=6,
        font=config.FONT_MONO if mono else config.FONT, highlightthickness=1,
        highlightbackground=config.BORDER, highlightcolor=config.CYAN,
        selectbackground=config.SELEKSI, selectforeground=config.TEXT, state="disabled",
    )
    scroll = ttk.Scrollbar(bingkai, orient="vertical", command=teks.yview)
    teks.configure(yscrollcommand=scroll.set)
    teks.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    return bingkai, teks


def isi_text(teks, isi):
    """Ganti isi tk.Text read-only."""
    teks.configure(state="normal")
    teks.delete("1.0", "end")
    teks.insert("1.0", isi)
    teks.configure(state="disabled")


def buat_listbox(parent, tinggi=6):
    return tk.Listbox(
        parent, height=tinggi, selectmode="multiple", exportselection=False,
        bg=config.INPUT, fg=config.TEXT, selectbackground=config.CYAN,
        selectforeground=config.DARK_TEXT, highlightthickness=1,
        highlightbackground=config.BORDER, highlightcolor=config.CYAN, relief="flat",
        font=config.FONT_KECIL, activestyle="none",
    )


def format_detail_riwayat(record):
    """Susun teks detail lengkap satu record riwayat (dari snapshot tersimpan)."""
    customer = record.get("customer", {})
    masukan = record.get("input", {})
    hasil = record.get("hasil", {})
    penjelasan = record.get("penjelasan", {})
    baris = [
        f"ID Konsultasi      : {record.get('id', '-')}",
        f"Tanggal            : {record.get('tanggal', '-')}",
        f"Versi pengetahuan  : {record.get('versi_pengetahuan', '-')}",
        "",
        "DATA CUSTOMER",
        f"  Nama             : {customer.get('nama', '-')}",
        f"  No. HP           : {customer.get('no_hp', '-')}",
        f"  Merek/Tipe Motor : {customer.get('merek_tipe_motor', '-')}",
        "",
        "INPUT",
        f"  Jenis motor      : {masukan.get('jenis_motor', '-')} "
        f"(CF {inferensi.format_angka(masukan.get('cf_jenis_motor', 1.0))})",
    ]
    for item in masukan.get("intensitas", []):
        baris.append(f"  Intensitas       : {item.get('nilai')} "
                     f"(CF user {inferensi.format_angka(item.get('cf_user', 0))})")
    for item in masukan.get("kondisi_mesin", []):
        baris.append(f"  Kondisi mesin    : {item.get('nilai')} "
                     f"(CF user {inferensi.format_angka(item.get('cf_user', 0))})")
    baris += ["", "HASIL", f"  Spesifikasi      : {hasil.get('spesifikasi', '-')}"]
    peringkat = hasil.get("peringkat", [])
    if not peringkat:
        baris.append("  Tidak ada rekomendasi yang layak.")
    for p in peringkat:
        baris.append(f"  {p.get('peringkat')}. {p.get('jenis_oli')} - "
                     f"{inferensi.format_persen(p.get('cf_akhir', 0))}")
    baris += ["", "LOG PROSES (snapshot saat konsultasi)", penjelasan.get("log_proses", "-")]
    return "\n".join(baris)


# ===========================================================================
# Tab Konsultasi
# ===========================================================================
class KonsultasiTab(ttk.Frame):
    """Form konsultasi: faktor kondisi motor, data customer, dan hasil."""

    def __init__(self, master, app):
        super().__init__(master, padding=config.PAD)
        self.app = app
        self.var_motor = tk.StringVar()
        self.var_intensitas = tk.StringVar()
        self.var_keyakinan_intensitas = tk.StringVar()
        self.var_nama = tk.StringVar()
        self.var_no_hp = tk.StringVar()
        self.var_merek = tk.StringVar()
        self.var_tanggal = tk.StringVar()
        self.kondisi = {}

        self._bangun_banner()
        atas = ttk.Frame(self)
        atas.pack(fill="x", pady=(config.PAD, 0))
        atas.columnconfigure(0, weight=3)
        atas.columnconfigure(1, weight=2)
        self._bangun_faktor(atas)
        self._bangun_customer(atas)
        self._bangun_hasil()
        self.muat_ulang_faktor()
        self._perbarui_jam()

    # ---- Pembangunan widget ------------------------------------------------
    def _bangun_banner(self):
        banner = ttk.Frame(self, style="Panel.TFrame", padding=(14, 8))
        banner.pack(fill="x")
        ttk.Label(banner, text=config.NAMA_APLIKASI, style="Judul.TLabel").pack(anchor="w")
        ttk.Label(banner, text=f"{config.DESKRIPSI_APLIKASI}   |   Metode: "
                  f"{config.IDENTITAS_METODE}", style="Muted.TLabel").pack(anchor="w")

    def _bangun_faktor(self, parent):
        frame = ttk.Labelframe(parent, text="Faktor Kondisi Motor", padding=config.PAD)
        frame.grid(row=0, column=0, sticky="nsew", padx=(0, config.PAD))
        self.isi_faktor = ttk.Frame(frame, style="Panel.TFrame")
        self.isi_faktor.pack(fill="both", expand=True)

    def _bangun_customer(self, parent):
        kanan = ttk.Frame(parent)
        kanan.grid(row=0, column=1, sticky="nsew")
        frame = ttk.Labelframe(kanan, text="Data Customer", padding=config.PAD)
        frame.pack(fill="x")
        frame.columnconfigure(1, weight=1)
        for baris, (label, var) in enumerate((
            ("Nama Customer", self.var_nama),
            ("No. HP", self.var_no_hp),
            ("Merek/Tipe Motor", self.var_merek),
        )):
            ttk.Label(frame, text=label, style="Panel.TLabel").grid(
                row=baris, column=0, sticky="w", pady=3, padx=(0, config.PAD))
            ttk.Entry(frame, textvariable=var, width=30).grid(
                row=baris, column=1, sticky="ew", pady=3)
        ttk.Label(frame, text="Tanggal Konsultasi", style="Panel.TLabel").grid(
            row=3, column=0, sticky="w", pady=3)
        ttk.Label(frame, textvariable=self.var_tanggal, style="Bold.TLabel").grid(
            row=3, column=1, sticky="w", pady=3)
        ttk.Label(frame, text="Tanggal diisi otomatis dari jam komputer. "
                  "No. HP: 08..., 628..., atau +628...", style="Muted.TLabel",
                  wraplength=330).grid(row=4, column=0, columnspan=2, sticky="w", pady=(4, 0))

        tombol = ttk.Frame(kanan)
        tombol.pack(fill="x", pady=(config.PAD, 0))
        ttk.Button(tombol, text="Jalankan Konsultasi", style="Primary.TButton",
                   command=self._jalankan).pack(side="left", fill="x", expand=True,
                                                padx=(0, config.PAD_KECIL))
        ttk.Button(tombol, text="Reset Form", command=self.reset_form).pack(
            side="left", fill="x", expand=True)

    def _bangun_hasil(self):
        frame = ttk.Labelframe(self, text="Hasil Konsultasi", padding=config.PAD)
        frame.pack(fill="both", expand=True, pady=(config.PAD, 0))
        frame.columnconfigure(0, weight=3)
        frame.columnconfigure(1, weight=2)
        frame.rowconfigure(1, weight=1)
        ttk.Label(frame, text="Log Proses", style="Sub.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(frame, text="Kesimpulan", style="Sub.TLabel").grid(
            row=0, column=1, sticky="w", padx=(config.PAD, 0))
        bingkai_log, self.text_log = buat_text(frame, tinggi=8, mono=True)
        bingkai_log.grid(row=1, column=0, sticky="nsew")
        bingkai_kes, self.text_kesimpulan = buat_text(frame, tinggi=8)
        bingkai_kes.grid(row=1, column=1, sticky="nsew", padx=(config.PAD, 0))

    def muat_ulang_faktor(self):
        """Bangun ulang pilihan faktor dari basis pengetahuan aktif."""
        for widget in self.isi_faktor.winfo_children():
            widget.destroy()
        self.kondisi.clear()
        per_kategori = {k: [f for f in self.app.basis["faktor"] if f["kategori"] == k]
                        for k in config.KATEGORI_FAKTOR}
        for var, kategori in ((self.var_motor, config.KATEGORI_JENIS_MOTOR),
                              (self.var_intensitas, config.KATEGORI_INTENSITAS)):
            if var.get() not in {f["id"] for f in per_kategori[kategori]}:
                var.set("")

        isi = self.isi_faktor
        baris = 0
        ttk.Label(isi, text="A. Jenis Motor", style="Sub.TLabel").grid(
            row=baris, column=0, columnspan=2, sticky="w")
        baris += 1
        kotak = ttk.Frame(isi, style="Panel.TFrame")
        kotak.grid(row=baris, column=0, columnspan=2, sticky="w", padx=(14, 0), pady=(2, 6))
        for f in per_kategori[config.KATEGORI_JENIS_MOTOR]:
            ttk.Radiobutton(kotak, text=f["nama"], value=f["id"],
                            variable=self.var_motor).pack(side="left", padx=(0, 14))
        ttk.Label(kotak, text="CF user otomatis 1,0 (menentukan spesifikasi JASO)",
                  style="Muted.TLabel").pack(side="left")
        baris += 1

        ttk.Label(isi, text="B. Intensitas Penggunaan", style="Sub.TLabel").grid(
            row=baris, column=0, columnspan=2, sticky="w")
        baris += 1
        kotak = ttk.Frame(isi, style="Panel.TFrame")
        kotak.grid(row=baris, column=0, columnspan=2, sticky="w", padx=(14, 0), pady=(2, 6))
        for f in per_kategori[config.KATEGORI_INTENSITAS]:
            ttk.Radiobutton(kotak, text=f["nama"], value=f["id"],
                            variable=self.var_intensitas).pack(side="left", padx=(0, 14))
        ttk.Label(kotak, text="Keyakinan:", style="Panel.TLabel").pack(side="left", padx=(6, 4))
        ttk.Combobox(kotak, textvariable=self.var_keyakinan_intensitas, state="readonly",
                     values=config.LABEL_KEYAKINAN, width=14).pack(side="left")
        baris += 1

        ttk.Label(isi, text="C. Kondisi Mesin", style="Sub.TLabel").grid(
            row=baris, column=0, columnspan=2, sticky="w")
        baris += 1
        for f in per_kategori[config.KATEGORI_KONDISI]:
            var = tk.BooleanVar(value=False)
            var_yakin = tk.StringVar()
            teks = f["nama"] + (" (eksklusif)" if f["tipe_input"] == "exclusive" else "")
            ttk.Checkbutton(isi, text=teks, variable=var,
                            command=lambda fid=f["id"]: self._on_kondisi(fid)).grid(
                row=baris, column=0, sticky="w", padx=(14, 10), pady=1)
            combo = ttk.Combobox(isi, textvariable=var_yakin, state="readonly",
                                 values=config.LABEL_KEYAKINAN, width=14)
            combo.grid(row=baris, column=1, sticky="w", pady=1)
            combo.grid_remove()
            self.kondisi[f["id"]] = {"faktor": f, "var": var, "var_keyakinan": var_yakin,
                                     "combo": combo}
            baris += 1

    # ---- Perilaku form ----------------------------------------------------
    def _sembunyikan_kondisi(self, data):
        data["var"].set(False)
        data["var_keyakinan"].set("")
        data["combo"].grid_remove()

    def _on_kondisi(self, id_faktor):
        """Atur eksklusivitas kondisi Normal dan tampilkan Combobox keyakinan."""
        data = self.kondisi[id_faktor]
        if not data["var"].get():
            self._sembunyikan_kondisi(data)
            return
        eksklusif = data["faktor"]["tipe_input"] == "exclusive"
        for fid, lain in self.kondisi.items():
            if fid == id_faktor or not lain["var"].get():
                continue
            if eksklusif or lain["faktor"]["tipe_input"] == "exclusive":
                self._sembunyikan_kondisi(lain)
        data["combo"].grid()

    def _perbarui_jam(self):
        self.var_tanggal.set(datetime.now().strftime(config.FORMAT_TANGGAL))
        self.after(1000, self._perbarui_jam)

    def ambil_form(self):
        """Kumpulkan nilai form menjadi dict untuk divalidasi App."""
        return {
            "nama": self.var_nama.get(),
            "no_hp": self.var_no_hp.get(),
            "merek_tipe_motor": self.var_merek.get(),
            "jenis_motor": self.var_motor.get() or None,
            "intensitas": self.var_intensitas.get() or None,
            "keyakinan_intensitas": self.var_keyakinan_intensitas.get() or None,
            "kondisi_mesin": {
                fid: d["var_keyakinan"].get() or None
                for fid, d in self.kondisi.items() if d["var"].get()
            },
        }

    def _jalankan(self):
        self.app.jalankan_konsultasi(self.ambil_form())

    def reset_form(self):
        for var in (self.var_motor, self.var_intensitas, self.var_keyakinan_intensitas,
                    self.var_nama, self.var_no_hp, self.var_merek):
            var.set("")
        for data in self.kondisi.values():
            self._sembunyikan_kondisi(data)
        isi_text(self.text_log, "")
        isi_text(self.text_kesimpulan, "")

    def tampilkan_hasil(self, proses):
        isi_text(self.text_log, proses["log_proses"])
        isi_text(self.text_kesimpulan, proses["kesimpulan"])


# ===========================================================================
# Jendela Hasil Konsultasi
# ===========================================================================
class HasilKonsultasiWindow(tk.Toplevel):
    """Pop-up ringkasan hasil konsultasi dari snapshot record riwayat."""

    def __init__(self, app, record, tersimpan=True):
        super().__init__(app)
        self.app = app
        self.title("Hasil Konsultasi")
        self.geometry(config.UKURAN_HASIL)
        self.configure(bg=config.BG)
        self.transient(app)

        isi = ttk.Frame(self, style="Panel.TFrame", padding=config.PAD * 2)
        isi.pack(fill="both", expand=True)
        ttk.Label(isi, text="Hasil Konsultasi", style="Judul.TLabel").pack(anchor="w")
        if not tersimpan:
            ttk.Label(isi, text="Catatan: konsultasi ini BELUM tersimpan ke riwayat.",
                      style="Danger.TLabel").pack(anchor="w")

        self._bagian_customer(isi, record)
        self._bagian_ranking(isi, record)
        self._bagian_saran(isi, record)

        tombol = ttk.Frame(isi, style="Panel.TFrame")
        tombol.pack(fill="x", pady=(config.PAD, 0))
        ttk.Button(tombol, text="Tutup", command=self.destroy).pack(side="right")
        ttk.Button(tombol, text="Lihat Riwayat", style="Primary.TButton",
                   command=self._lihat_riwayat).pack(side="right", padx=(0, config.PAD))
        self.focus_set()

    def _bagian_customer(self, parent, record):
        frame = ttk.Labelframe(parent, text="Data Customer", padding=config.PAD)
        frame.pack(fill="x", pady=(config.PAD, 0))
        customer = record.get("customer", {})
        for baris, (label, nilai) in enumerate((
            ("Nama", customer.get("nama", "-")),
            ("No. HP", customer.get("no_hp", "-")),
            ("Merek/Tipe Motor", customer.get("merek_tipe_motor", "-")),
            ("Jenis Motor", record.get("input", {}).get("jenis_motor", "-")),
            ("Tanggal Konsultasi", record.get("tanggal", "-")),
        )):
            ttk.Label(frame, text=label, style="Muted.TLabel").grid(
                row=baris, column=0, sticky="w", padx=(0, config.PAD))
            ttk.Label(frame, text=nilai, style="Panel.TLabel").grid(row=baris, column=1, sticky="w")

    def _bagian_ranking(self, parent, record):
        frame = ttk.Labelframe(parent, text="Ranking Rekomendasi", padding=config.PAD)
        frame.pack(fill="x", pady=(config.PAD, 0))
        frame.columnconfigure(0, weight=1)
        hasil = record.get("hasil", {})
        peringkat = hasil.get("peringkat", [])
        if not peringkat:
            ttk.Label(frame, style="Danger.TLabel", wraplength=480,
                      text="Sistem belum dapat memberikan rekomendasi. Periksa buku manual "
                           "kendaraan atau konsultasikan dengan teknisi.").grid(sticky="w")
        baris = 0
        for p in peringkat:
            ttk.Label(frame, text=f"{p['peringkat']}. {p['jenis_oli']}",
                      style="Bold.TLabel").grid(row=baris, column=0, sticky="w")
            ttk.Label(frame, text=inferensi.format_persen(p["cf_akhir"]),
                      style="Sub.TLabel").grid(row=baris, column=1, sticky="e")
            bar = ttk.Progressbar(frame, style="Cyan.Horizontal.TProgressbar",
                                  maximum=100, value=p["persentase"])
            bar.grid(row=baris + 1, column=0, columnspan=2, sticky="ew", pady=(2, 6))
            baris += 2
        for t in hasil.get("tereliminasi", []):
            ttk.Label(frame, style="Muted.TLabel", wraplength=480,
                      text=f"Tidak layak: {t['jenis_oli']} - {t['alasan']}").grid(
                row=baris, column=0, columnspan=2, sticky="w")
            baris += 1

    def _bagian_saran(self, parent, record):
        frame = ttk.Labelframe(parent, text="Saran", padding=config.PAD)
        frame.pack(fill="both", expand=True, pady=(config.PAD, 0))
        saran = record.get("hasil", {}).get("saran", {})
        if saran:
            baris = [
                f"Spesifikasi JASO : {saran.get('spesifikasi_jaso', '-')}",
                f"Kekentalan SAE   : {saran.get('kekentalan_sae') or '-'}",
                f"Interval ganti   : {saran.get('interval_penggantian') or '-'}",
            ]
            if saran.get("informasi"):
                baris.append(f"Informasi        : {saran['informasi']}")
            baris.append("")
            baris.append("Tips:")
            baris += [f"- {t}" for t in saran.get("tips", [])]
            teks = "\n".join(baris)
        else:
            teks = ("Spesifikasi yang dibutuhkan: "
                    f"{record.get('hasil', {}).get('spesifikasi', '-')}\n"
                    "Belum ada saran karena tidak ada rekomendasi yang layak.")
        bingkai, text = buat_text(frame, tinggi=7)
        bingkai.pack(fill="both", expand=True)
        isi_text(text, teks)

    def _lihat_riwayat(self):
        self.app.tampilkan_riwayat()
        self.destroy()


class DetailRiwayatWindow(tk.Toplevel):
    """Jendela detail lengkap satu riwayat konsultasi."""

    def __init__(self, app, record):
        super().__init__(app)
        self.title(f"Detail Konsultasi {record.get('id', '')}")
        self.geometry(config.UKURAN_DETAIL)
        self.configure(bg=config.BG)
        self.transient(app)
        isi = ttk.Frame(self, style="Panel.TFrame", padding=config.PAD * 2)
        isi.pack(fill="both", expand=True)
        bingkai, text = buat_text(isi, tinggi=20, mono=True)
        bingkai.pack(fill="both", expand=True)
        isi_text(text, format_detail_riwayat(record))
        ttk.Button(isi, text="Tutup", command=self.destroy).pack(anchor="e", pady=(config.PAD, 0))


# ===========================================================================
# Tab Riwayat Konsultasi
# ===========================================================================
class RiwayatTab(ttk.Frame):
    KOLOM = (
        ("tanggal", "Tanggal", 140),
        ("nama", "Nama Customer", 150),
        ("no_hp", "No. HP", 120),
        ("merek", "Merek/Tipe", 150),
        ("jenis", "Jenis Motor", 100),
        ("rekomendasi", "Rekomendasi", 160),
        ("keyakinan", "Keyakinan", 90),
    )

    def __init__(self, master, app):
        super().__init__(master, padding=config.PAD)
        self.app = app
        self._data = {}

        bingkai = ttk.Frame(self, style="Panel.TFrame")
        bingkai.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(bingkai, columns=[k for k, _, _ in self.KOLOM],
                                 show="headings", selectmode="browse")
        for kunci, judul, lebar in self.KOLOM:
            self.tree.heading(kunci, text=judul, anchor="w")
            self.tree.column(kunci, width=lebar, minwidth=50, anchor="w")
        scroll = ttk.Scrollbar(bingkai, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda _e: self.lihat_detail())

        bawah = ttk.Frame(self)
        bawah.pack(fill="x", pady=(config.PAD, 0))
        self.var_status = tk.StringVar()
        self.label_status = ttk.Label(bawah, textvariable=self.var_status)
        self.label_status.pack(side="left")
        ttk.Button(bawah, text="Hapus Riwayat", style="Danger.TButton",
                   command=self.hapus).pack(side="right")
        ttk.Button(bawah, text="Lihat Detail", style="Primary.TButton",
                   command=self.lihat_detail).pack(side="right", padx=config.PAD)
        ttk.Button(bawah, text="Muat Ulang", command=self.refresh_data).pack(side="right")

    def refresh_data(self):
        """Muat ulang riwayat dari JSON; terbaru di atas."""
        self.tree.delete(*self.tree.get_children())
        self._data = {}
        try:
            riwayat = data_manager.load_riwayat()
        except DataError as e:
            self.var_status.set("Riwayat tidak dapat dimuat. " + str(e).splitlines()[0])
            self.label_status.configure(foreground=config.DANGER)
            return False
        urut = sorted(riwayat, key=lambda r: (r.get("tanggal", ""), r.get("id", "")),
                      reverse=True)
        for r in urut:
            peringkat = r.get("hasil", {}).get("peringkat", [])
            utama = peringkat[0] if peringkat else None
            customer = r.get("customer", {})
            self.tree.insert("", "end", iid=r["id"], values=(
                r.get("tanggal", "-"), customer.get("nama", "-"), customer.get("no_hp", "-"),
                customer.get("merek_tipe_motor", "-"), r.get("input", {}).get("jenis_motor", "-"),
                utama["jenis_oli"] if utama else "Tidak ada rekomendasi",
                inferensi.format_persen(utama["cf_akhir"]) if utama else "-",
            ))
            self._data[r["id"]] = r
        self.var_status.set(f"{len(urut)} riwayat konsultasi")
        self.label_status.configure(foreground=config.MUTED)
        return True

    def _terpilih(self):
        pilihan = self.tree.selection()
        if not pilihan:
            messagebox.showinfo("Riwayat", "Pilih satu riwayat terlebih dahulu.", parent=self)
            return None
        return self._data.get(pilihan[0])

    def lihat_detail(self):
        record = self._terpilih()
        if record:
            DetailRiwayatWindow(self.app, record)

    def hapus(self):
        record = self._terpilih()
        if not record:
            return
        nama = record.get("customer", {}).get("nama", "-")
        if not messagebox.askyesno(
            "Konfirmasi Hapus",
            f"Hapus riwayat {record['id']} atas nama {nama}?\n"
            "Tindakan ini tidak dapat dibatalkan.", parent=self):
            return
        try:
            data_manager.hapus_riwayat(record["id"])
        except DataError as e:
            messagebox.showerror("Gagal menghapus", str(e), parent=self)
        self.refresh_data()


# ===========================================================================
# Tab Info Oli
# ===========================================================================
INFO_OLI = (
    ("judul", "A. JENIS OLI"),
    ("sub", "Oli Mineral"),
    ("isi", "Menggunakan bahan dasar (base oil) dari minyak bumi hasil penyulingan. "
            "Umumnya harganya lebih terjangkau. Ketahanan terhadap suhu tinggi dan oksidasi "
            "umumnya lebih rendah dibanding oli sintetis."),
    ("sub", "Oli Semi-Sintetis"),
    ("isi", "Menggunakan campuran bahan dasar mineral dan sintetis. Karakteristiknya berada "
            "di antara oli mineral dan oli sintetis; komposisi campuran berbeda-beda "
            "antarproduk."),
    ("sub", "Oli Sintetis"),
    ("isi", "Menggunakan bahan dasar hasil proses kimia/rekayasa (misalnya PAO, ester, atau "
            "base oil hasil hydrocracking). Umumnya lebih stabil pada suhu tinggi dan lebih "
            "tahan oksidasi, dengan harga lebih tinggi."),
    ("isi", "Jenis bahan dasar tidak menentukan spesifikasi JASO. Spesifikasi tertera pada "
            "kemasan produk masing-masing."),
    ("judul", "B. SPESIFIKASI JASO (JASO T903)"),
    ("sub", "JASO MA / MA1 / MA2"),
    ("isi", "Untuk motor 4-tak dengan kopling basah yang terendam oli mesin, umumnya motor "
            "bebek, sport, dan motor bertransmisi manual. Oli MA memiliki karakteristik gesek "
            "yang sesuai agar kopling tidak selip. MA1 dan MA2 adalah subkategori MA; MA2 "
            "memiliki tingkat gesek lebih tinggi."),
    ("sub", "JASO MB"),
    ("isi", "Untuk motor 4-tak yang koplingnya tidak terendam oli mesin, umumnya skuter "
            "matik (CVT). Oli MB memiliki karakteristik gesek lebih rendah sehingga tidak "
            "dianjurkan untuk motor berkopling basah."),
    ("isi", "Selalu utamakan spesifikasi yang tertulis di buku manual kendaraan."),
    ("judul", "C. KEKENTALAN SAE"),
    ("isi", "Kode kekentalan mengikuti standar SAE J300, contoh 10W-30. Angka sebelum huruf "
            "W (winter) menunjukkan kekentalan pada suhu dingin: makin kecil, makin mudah oli "
            "mengalir saat mesin dingin. Angka setelahnya menunjukkan kekentalan pada suhu "
            "kerja mesin: makin besar, makin kental. Pilih kekentalan sesuai buku manual."),
    ("judul", "D. TIPS PERAWATAN"),
    ("isi", "- Periksa level oli secara berkala dengan cara yang dijelaskan buku manual "
            "(misalnya posisi motor tegak dan mesin dalam kondisi yang ditentukan)."),
    ("isi", "- Periksa kondisi oli: warna sangat gelap, bau terbakar, atau adanya partikel "
            "dapat menjadi tanda oli perlu diganti atau mesin perlu diperiksa."),
    ("isi", "- Ganti oli sesuai interval di buku manual kendaraan (berdasarkan jarak tempuh "
            "atau waktu, mana yang lebih dahulu tercapai)."),
    ("isi", "- Gunakan oli dengan spesifikasi JASO dan kekentalan SAE yang sesuai; "
            "spesifikasi yang salah dapat menyebabkan kopling selip atau pelumasan kurang "
            "optimal."),
    ("judul", "CATATAN SISTEM PAKAR"),
    ("isi", "Nilai Certainty Factor (CF) adalah tingkat keyakinan berdasarkan basis "
            "pengetahuan, bukan probabilitas ilmiah, jaminan kualitas oli, atau jaminan bahwa "
            "produk tertentu pasti cocok. Nilai CF pakar pada prototype ini masih contoh."),
)


class InfoOliTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master, padding=config.PAD)
        self.app = app
        bingkai, self.text = buat_text(self, tinggi=30)
        bingkai.pack(fill="both", expand=True)
        self.text.tag_configure("judul", foreground=config.CYAN, font=config.FONT_SUBJUDUL,
                                spacing1=12, spacing3=4)
        self.text.tag_configure("sub", foreground=config.TEXT, font=config.FONT_TEBAL,
                                spacing1=6)
        self.text.tag_configure("isi", foreground=config.TEXT, lmargin1=12, lmargin2=12,
                                spacing3=4)
        self.text.configure(state="normal")
        for tag, isi in INFO_OLI:
            self.text.insert("end", isi + "\n", tag)
        self.text.configure(state="disabled")


# ===========================================================================
# Tab Kelola Pengetahuan (admin)
# ===========================================================================
class _PanelCrud(ttk.Frame):
    """Kerangka subtab CRUD: Treeview di kiri, form di kanan."""

    KOLOM = ()
    JUDUL_FORM = "Form"

    def __init__(self, master, app):
        super().__init__(master, style="Panel.TFrame", padding=config.PAD)
        self.app = app
        self.id_terpilih = None

        kiri = ttk.Frame(self, style="Panel.TFrame")
        kiri.pack(side="left", fill="both", expand=True)
        self.tree = ttk.Treeview(kiri, columns=[k for k, _, _ in self.KOLOM],
                                 show="headings", selectmode="browse")
        for kunci, judul, lebar in self.KOLOM:
            self.tree.heading(kunci, text=judul, anchor="w")
            self.tree.column(kunci, width=lebar, minwidth=50, anchor="w")
        scroll = ttk.Scrollbar(kiri, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._on_pilih)

        self.form = ttk.Labelframe(self, text=self.JUDUL_FORM, padding=config.PAD)
        self.form.pack(side="right", fill="y", padx=(config.PAD, 0))
        self.form.columnconfigure(1, weight=1)
        self._bangun_form()

        tombol = ttk.Frame(self.form, style="Panel.TFrame")
        tombol.grid(row=99, column=0, columnspan=2, sticky="ew", pady=(config.PAD, 0))
        for kolom, (teks, gaya, perintah) in enumerate((
            ("Tambah", "Primary.TButton", self.tambah),
            ("Ubah", "TButton", self.ubah),
            ("Hapus", "Danger.TButton", self.hapus),
            ("Bersihkan", "TButton", self.bersihkan),
        )):
            tombol.columnconfigure(kolom, weight=1, uniform="tombol")
            ttk.Button(tombol, text=teks, style=gaya, command=perintah, padding=(4, 5)).grid(
                row=0, column=kolom, sticky="ew", padx=(0 if kolom == 0 else 2, 0))

    def _baris_entry(self, baris, label, var, lebar=28):
        ttk.Label(self.form, text=label, style="Panel.TLabel").grid(
            row=baris, column=0, sticky="w", pady=2, padx=(0, config.PAD))
        entry = ttk.Entry(self.form, textvariable=var, width=lebar)
        entry.grid(row=baris, column=1, sticky="ew", pady=2)
        return entry

    def _baris_combo(self, baris, label, var, nilai, lebar=26):
        ttk.Label(self.form, text=label, style="Panel.TLabel").grid(
            row=baris, column=0, sticky="w", pady=2, padx=(0, config.PAD))
        combo = ttk.Combobox(self.form, textvariable=var, values=nilai, state="readonly",
                             width=lebar)
        combo.grid(row=baris, column=1, sticky="ew", pady=2)
        return combo

    def _on_pilih(self, _event=None):
        pilihan = self.tree.selection()
        if pilihan:
            self.id_terpilih = pilihan[0]
            self.isi_form(self.id_terpilih)

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for baris in self.data_tree():
            self.tree.insert("", "end", iid=baris[0], values=baris)
        if self.id_terpilih and self.tree.exists(self.id_terpilih):
            self.tree.selection_set(self.id_terpilih)
        else:
            self.id_terpilih = None
        self.segarkan_pilihan()

    def _id_form(self):
        return self.var_id.get().strip()

    def _wajib_terpilih(self):
        if not self.id_terpilih:
            messagebox.showinfo("Kelola Pengetahuan", "Pilih data di tabel terlebih dahulu.",
                                parent=self)
            return False
        if self._id_form() != self.id_terpilih:
            messagebox.showwarning(
                "Kelola Pengetahuan",
                "ID tidak dapat diubah. Untuk mengganti ID, hapus data lalu tambahkan baru.",
                parent=self)
            return False
        return True

    def hapus(self):
        if not self.id_terpilih:
            messagebox.showinfo("Kelola Pengetahuan", "Pilih data di tabel terlebih dahulu.",
                                parent=self)
            return
        if not messagebox.askyesno("Konfirmasi Hapus", f"Hapus {self.id_terpilih}?", parent=self):
            return
        id_hapus = self.id_terpilih
        if self.app.ubah_basis(lambda b: self.hapus_dari(b, id_hapus), f"{id_hapus} dihapus."):
            self.bersihkan()

    def tambah(self):
        try:
            data = self.baca_form()
        except ValueError as e:
            messagebox.showwarning("Input tidak valid", str(e), parent=self)
            return
        if self.app.ubah_basis(lambda b: self.tambah_ke(b, data), f"{data['id']} ditambahkan."):
            self.id_terpilih = data["id"]
            self.refresh()

    def ubah(self):
        if not self._wajib_terpilih():
            return
        try:
            data = self.baca_form()
        except ValueError as e:
            messagebox.showwarning("Input tidak valid", str(e), parent=self)
            return
        self.app.ubah_basis(lambda b: self.ubah_di(b, data), f"{data['id']} diperbarui.")

    # Diimplementasikan subkelas:
    def _bangun_form(self): raise NotImplementedError
    def data_tree(self): raise NotImplementedError
    def isi_form(self, id_data): raise NotImplementedError
    def baca_form(self): raise NotImplementedError
    def tambah_ke(self, basis, data): raise NotImplementedError
    def ubah_di(self, basis, data): raise NotImplementedError
    def hapus_dari(self, basis, id_data): raise NotImplementedError
    def bersihkan(self): raise NotImplementedError

    def segarkan_pilihan(self):
        """Perbarui pilihan Combobox/Listbox yang bergantung pada basis."""


def _cari(daftar, id_data):
    for indeks, item in enumerate(daftar):
        if item.get("id") == id_data:
            return indeks
    raise ValueError(f"Data {id_data} tidak ditemukan.")


def _aturan_pengguna(basis, id_faktor=None, id_rek=None):
    return [a["id"] for a in basis["aturan"]
            if (id_faktor and id_faktor in a["kondisi"]) or (id_rek and a["then"] == id_rek)]


class FaktorPanel(_PanelCrud):
    KOLOM = (("id", "ID", 60), ("nama", "Nama", 140), ("kategori", "Kategori", 150),
             ("tipe", "Tipe Input", 90), ("jaso", "JASO", 110))
    JUDUL_FORM = "Form Faktor"

    def _bangun_form(self):
        self.var_id, self.var_nama = tk.StringVar(), tk.StringVar()
        self.var_kategori, self.var_tipe, self.var_jaso = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self._baris_entry(0, "ID", self.var_id)
        self._baris_entry(1, "Nama", self.var_nama)
        self.combo_kategori = self._baris_combo(
            2, "Kategori", self.var_kategori, [config.LABEL_KATEGORI[k] for k in config.KATEGORI_FAKTOR])
        self.combo_kategori.bind("<<ComboboxSelected>>", lambda _e: self._sesuaikan_kategori())
        self.combo_tipe = self._baris_combo(3, "Tipe Input", self.var_tipe, [])
        self.entry_jaso = self._baris_entry(4, "JASO (jenis motor)", self.var_jaso)
        ttk.Label(self.form, style="Muted.TLabel", wraplength=280,
                  text="JASO hanya untuk kategori Jenis Motor, pisahkan dengan koma, "
                       "contoh: MA, MA2. Jenis motor tidak dipakai sebagai evidence CF.").grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(4, 0))

    def _kategori_form(self):
        for kunci, label in config.LABEL_KATEGORI.items():
            if label == self.var_kategori.get():
                return kunci
        return None

    def _sesuaikan_kategori(self):
        kategori = self._kategori_form()
        pilihan = config.TIPE_INPUT_PER_KATEGORI.get(kategori, ())
        self.combo_tipe.configure(values=pilihan)
        if self.var_tipe.get() not in pilihan:
            self.var_tipe.set(pilihan[0] if pilihan else "")
        if kategori == config.KATEGORI_JENIS_MOTOR:
            self.entry_jaso.state(["!disabled"])
        else:
            self.var_jaso.set("")
            self.entry_jaso.state(["disabled"])

    def _jaso(self, basis, id_faktor):
        for s in basis["spesifikasi_motor"]:
            if s["id_faktor"] == id_faktor:
                return s["spesifikasi_jaso"]
        return []

    def data_tree(self):
        b = self.app.basis
        return [(f["id"], f["nama"], config.LABEL_KATEGORI.get(f["kategori"], f["kategori"]),
                 f["tipe_input"], ", ".join(self._jaso(b, f["id"])))
                for f in b["faktor"]]

    def isi_form(self, id_data):
        f = self.app.basis["faktor"][_cari(self.app.basis["faktor"], id_data)]
        self.var_id.set(f["id"])
        self.var_nama.set(f["nama"])
        self.var_kategori.set(config.LABEL_KATEGORI.get(f["kategori"], ""))
        self._sesuaikan_kategori()
        self.var_tipe.set(f["tipe_input"])
        self.var_jaso.set(", ".join(self._jaso(self.app.basis, f["id"])))

    def baca_form(self):
        id_faktor, nama = self._id_form(), self.var_nama.get().strip()
        kategori = self._kategori_form()
        if not id_faktor or not nama:
            raise ValueError("ID dan Nama faktor wajib diisi.")
        if kategori is None:
            raise ValueError("Pilih kategori faktor.")
        jaso = validasi.parse_daftar_jaso(self.var_jaso.get())
        if kategori == config.KATEGORI_JENIS_MOTOR and not jaso:
            raise ValueError("Jenis motor wajib memiliki spesifikasi JASO.")
        return {"id": id_faktor, "nama": nama, "kategori": kategori,
                "tipe_input": self.var_tipe.get(), "jaso": jaso}

    def _set_spesifikasi(self, basis, data):
        basis["spesifikasi_motor"] = [s for s in basis["spesifikasi_motor"]
                                      if s["id_faktor"] != data["id"]]
        if data["kategori"] == config.KATEGORI_JENIS_MOTOR:
            basis["spesifikasi_motor"].append({"id_faktor": data["id"],
                                               "spesifikasi_jaso": data["jaso"]})

    def tambah_ke(self, basis, data):
        if any(f["id"] == data["id"] for f in basis["faktor"]):
            raise ValueError(f"ID {data['id']} sudah digunakan.")
        basis["faktor"].append({k: data[k] for k in ("id", "nama", "kategori", "tipe_input")})
        self._set_spesifikasi(basis, data)

    def ubah_di(self, basis, data):
        indeks = _cari(basis["faktor"], data["id"])
        basis["faktor"][indeks].update({k: data[k] for k in ("nama", "kategori", "tipe_input")})
        self._set_spesifikasi(basis, data)

    def hapus_dari(self, basis, id_data):
        dipakai = _aturan_pengguna(basis, id_faktor=id_data)
        if dipakai:
            raise ValueError(f"Faktor {id_data} masih dipakai aturan {', '.join(dipakai)}. "
                             "Hapus atau ubah aturan tersebut terlebih dahulu.")
        del basis["faktor"][_cari(basis["faktor"], id_data)]
        basis["spesifikasi_motor"] = [s for s in basis["spesifikasi_motor"]
                                      if s["id_faktor"] != id_data]

    def bersihkan(self):
        for var in (self.var_id, self.var_nama, self.var_kategori, self.var_tipe, self.var_jaso):
            var.set("")
        self.id_terpilih = None
        self.tree.selection_remove(*self.tree.selection())


class RekomendasiPanel(_PanelCrud):
    KOLOM = (("id", "ID", 60), ("jenis", "Jenis Oli", 140), ("jaso", "JASO", 110),
             ("sae", "SAE", 150), ("interval", "Interval", 150))
    JUDUL_FORM = "Form Rekomendasi"

    def _bangun_form(self):
        self.var_id, self.var_jenis, self.var_jaso = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.var_sae, self.var_interval = tk.StringVar(), tk.StringVar()
        self.var_info, self.var_ket = tk.StringVar(), tk.StringVar()
        self._baris_entry(0, "ID", self.var_id)
        self._baris_entry(1, "Jenis Oli", self.var_jenis)
        self._baris_entry(2, "Spesifikasi JASO", self.var_jaso)
        self._baris_entry(3, "Kekentalan SAE", self.var_sae)
        self._baris_entry(4, "Interval Ganti", self.var_interval)
        self._baris_entry(5, "Informasi", self.var_info)
        self._baris_entry(6, "Keterangan", self.var_ket)
        ttk.Label(self.form, style="Muted.TLabel", wraplength=280,
                  text="JASO dipisah koma (MA, MA1, MA2, MB). Isi SAE dan interval hanya "
                       "dari buku manual atau pakar.").grid(
            row=7, column=0, columnspan=2, sticky="w", pady=(4, 0))

    def data_tree(self):
        return [(r["id"], r["jenis_oli"], ", ".join(r["spesifikasi_jaso"]),
                 r.get("kekentalan_sae", ""), r.get("interval_penggantian", ""))
                for r in self.app.basis["rekomendasi"]]

    def isi_form(self, id_data):
        r = self.app.basis["rekomendasi"][_cari(self.app.basis["rekomendasi"], id_data)]
        self.var_id.set(r["id"])
        self.var_jenis.set(r["jenis_oli"])
        self.var_jaso.set(", ".join(r["spesifikasi_jaso"]))
        self.var_sae.set(r.get("kekentalan_sae", ""))
        self.var_interval.set(r.get("interval_penggantian", ""))
        self.var_info.set(r.get("informasi", ""))
        self.var_ket.set(r.get("keterangan", ""))

    def baca_form(self):
        id_rek, jenis = self._id_form(), self.var_jenis.get().strip()
        if not id_rek or not jenis:
            raise ValueError("ID dan Jenis Oli wajib diisi.")
        return {
            "id": id_rek, "jenis_oli": jenis,
            "spesifikasi_jaso": validasi.parse_daftar_jaso(self.var_jaso.get()),
            "kekentalan_sae": self.var_sae.get().strip(),
            "interval_penggantian": self.var_interval.get().strip(),
            "informasi": self.var_info.get().strip(),
            "keterangan": self.var_ket.get().strip(),
        }

    def tambah_ke(self, basis, data):
        if any(r["id"] == data["id"] for r in basis["rekomendasi"]):
            raise ValueError(f"ID {data['id']} sudah digunakan.")
        basis["rekomendasi"].append(data)

    def ubah_di(self, basis, data):
        basis["rekomendasi"][_cari(basis["rekomendasi"], data["id"])] = data

    def hapus_dari(self, basis, id_data):
        dipakai = _aturan_pengguna(basis, id_rek=id_data)
        if dipakai:
            raise ValueError(f"Rekomendasi {id_data} masih dipakai aturan {', '.join(dipakai)}. "
                             "Hapus atau ubah aturan tersebut terlebih dahulu.")
        del basis["rekomendasi"][_cari(basis["rekomendasi"], id_data)]

    def bersihkan(self):
        for var in (self.var_id, self.var_jenis, self.var_jaso, self.var_sae,
                    self.var_interval, self.var_info, self.var_ket):
            var.set("")
        self.id_terpilih = None
        self.tree.selection_remove(*self.tree.selection())


class AturanPanel(_PanelCrud):
    KOLOM = (("id", "ID Aturan", 80), ("if", "IF", 220), ("then", "THEN", 130),
             ("cf", "CF Pakar", 75))
    JUDUL_FORM = "Form Aturan CF"

    def _bangun_form(self):
        self.var_id, self.var_operator = tk.StringVar(), tk.StringVar(value="AND")
        self.var_then, self.var_cf, self.var_ket = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self._baris_entry(0, "ID Aturan", self.var_id)
        ttk.Label(self.form, text="IF (kondisi)", style="Panel.TLabel").grid(
            row=1, column=0, sticky="nw", pady=2)
        self.list_kondisi = buat_listbox(self.form, tinggi=7)
        self.list_kondisi.grid(row=1, column=1, sticky="ew", pady=2)
        self._baris_combo(2, "Operator", self.var_operator, config.OPERATOR_ATURAN)
        self.combo_then = self._baris_combo(3, "THEN", self.var_then, [])
        self._baris_entry(4, "CF Pakar (0-1)", self.var_cf)
        self._baris_entry(5, "Keterangan", self.var_ket)
        ttk.Label(self.form, style="Muted.TLabel", wraplength=280,
                  text="Pilih satu atau beberapa kondisi (klik untuk memilih). AND = semua "
                       "kondisi harus terpenuhi, CF(E) = minimum; OR = salah satu, CF(E) = "
                       "maksimum. Jenis motor tidak tersedia karena hanya menentukan JASO.").grid(
            row=6, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self._id_kondisi = []

    def segarkan_pilihan(self):
        basis = self.app.basis
        self._id_kondisi = [f["id"] for f in basis["faktor"]
                            if f["kategori"] != config.KATEGORI_JENIS_MOTOR]
        faktor = {f["id"]: f for f in basis["faktor"]}
        self.list_kondisi.delete(0, "end")
        for fid in self._id_kondisi:
            f = faktor[fid]
            self.list_kondisi.insert(
                "end", f"{fid} - {f['nama']} ({config.LABEL_KATEGORI[f['kategori']]})")
        self.combo_then.configure(
            values=[f"{r['id']} - {r['jenis_oli']}" for r in basis["rekomendasi"]])
        if self.id_terpilih:
            self.isi_form(self.id_terpilih)

    def data_tree(self):
        basis = self.app.basis
        nama_rek = {r["id"]: r["jenis_oli"] for r in basis["rekomendasi"]}
        return [(a["id"], inferensi.teks_kondisi(basis, a), nama_rek.get(a["then"], a["then"]),
                 inferensi.format_angka(a["cf_pakar"])) for a in basis["aturan"]]

    def isi_form(self, id_data):
        basis = self.app.basis
        a = basis["aturan"][_cari(basis["aturan"], id_data)]
        self.var_id.set(a["id"])
        self.list_kondisi.selection_clear(0, "end")
        for fid in a["kondisi"]:
            if fid in self._id_kondisi:
                self.list_kondisi.selection_set(self._id_kondisi.index(fid))
        self.var_operator.set(a["operator"])
        nama_rek = {r["id"]: r["jenis_oli"] for r in basis["rekomendasi"]}
        self.var_then.set(f"{a['then']} - {nama_rek.get(a['then'], '')}")
        self.var_cf.set(inferensi.format_angka(a["cf_pakar"]))
        self.var_ket.set(a.get("keterangan", ""))

    def baca_form(self):
        id_aturan = self._id_form()
        if not id_aturan:
            raise ValueError("ID aturan wajib diisi.")
        kondisi = [self._id_kondisi[i] for i in self.list_kondisi.curselection()]
        if not kondisi:
            raise ValueError("Pilih minimal satu kondisi IF.")
        if not self.var_then.get():
            raise ValueError("Pilih rekomendasi THEN.")
        return {
            "id": id_aturan,
            "kondisi": kondisi,
            "operator": self.var_operator.get() or "AND",
            "then": self.var_then.get().split(" - ", 1)[0],
            "cf_pakar": validasi.parse_cf_pakar(self.var_cf.get()),
            "keterangan": self.var_ket.get().strip(),
        }

    def tambah_ke(self, basis, data):
        if any(a["id"] == data["id"] for a in basis["aturan"]):
            raise ValueError(f"ID aturan {data['id']} sudah digunakan.")
        basis["aturan"].append(data)

    def ubah_di(self, basis, data):
        basis["aturan"][_cari(basis["aturan"], data["id"])] = data

    def hapus_dari(self, basis, id_data):
        del basis["aturan"][_cari(basis["aturan"], id_data)]

    def bersihkan(self):
        for var in (self.var_id, self.var_then, self.var_cf, self.var_ket):
            var.set("")
        self.var_operator.set("AND")
        self.list_kondisi.selection_clear(0, "end")
        self.id_terpilih = None
        self.tree.selection_remove(*self.tree.selection())


class KelolaPengetahuanTab(ttk.Frame):
    """Halaman admin; isi hanya ditampilkan setelah password benar."""

    def __init__(self, master, app):
        super().__init__(master, padding=config.PAD)
        self.app = app

        self.frame_kunci = ttk.Frame(self, style="Panel.TFrame", padding=30)
        ttk.Label(self.frame_kunci, text="Kelola Pengetahuan (khusus admin)",
                  style="Judul.TLabel").pack(anchor="w")
        ttk.Label(self.frame_kunci, style="Panel.TLabel", wraplength=700,
                  text="Halaman ini terkunci. Masukkan password admin untuk mengelola faktor, "
                       "rekomendasi, dan aturan CF.").pack(anchor="w", pady=(6, 12))
        ttk.Button(self.frame_kunci, text="Buka Akses Admin", style="Primary.TButton",
                   command=self.app.minta_akses_admin).pack(anchor="w")

        self.frame_isi = ttk.Frame(self)
        atas = ttk.Frame(self.frame_isi, style="Panel.TFrame", padding=(10, 6))
        atas.pack(fill="x")
        self.var_info = tk.StringVar()
        ttk.Label(atas, textvariable=self.var_info, style="Panel.TLabel").pack(side="left")
        ttk.Button(atas, text="Kunci Halaman", command=self.app.kunci_admin).pack(side="right")
        ttk.Button(atas, text="Ganti Password", command=self.app.ganti_password_admin).pack(
            side="right", padx=config.PAD)
        self.notebook = ttk.Notebook(self.frame_isi, style="Inner.TNotebook")
        self.notebook.pack(fill="both", expand=True, pady=(config.PAD, 0))
        self.panel = [
            (FaktorPanel(self.notebook, app), "Faktor"),
            (RekomendasiPanel(self.notebook, app), "Rekomendasi"),
            (AturanPanel(self.notebook, app), "Aturan CF"),
        ]
        for panel, judul in self.panel:
            self.notebook.add(panel, text=judul)
        self.perbarui_akses()

    def perbarui_akses(self):
        if self.app.admin_aktif:
            self.frame_kunci.pack_forget()
            self.frame_isi.pack(fill="both", expand=True)
            self.refresh_semua()
        else:
            self.frame_isi.pack_forget()
            self.frame_kunci.pack(fill="both", expand=True)

    def refresh_semua(self):
        self.var_info.set(f"Versi basis pengetahuan: {self.app.basis['versi']}   |   "
                          "Setiap perubahan menaikkan versi; riwayat lama tidak berubah.")
        for panel, _ in self.panel:
            panel.refresh()


# ===========================================================================
# Aplikasi utama (controller)
# ===========================================================================
class App(tk.Tk):
    def __init__(self, basis):
        super().__init__()
        self.basis = basis
        self.admin_aktif = False
        self.title(config.NAMA_APLIKASI)
        self.geometry(config.UKURAN_JENDELA)
        self.minsize(1000, 700)
        terapkan_tema(self)
        self._pasang_ikon()

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=config.PAD, pady=config.PAD)
        self.konsultasi_tab = KonsultasiTab(self.notebook, self)
        self.riwayat_tab = RiwayatTab(self.notebook, self)
        self.info_tab = InfoOliTab(self.notebook, self)
        self.kelola_tab = KelolaPengetahuanTab(self.notebook, self)
        self.notebook.add(self.konsultasi_tab, text="Konsultasi")
        self.notebook.add(self.riwayat_tab, text="Riwayat Konsultasi")
        self.notebook.add(self.info_tab, text="Info Oli")
        self.notebook.add(self.kelola_tab, text="Kelola Pengetahuan")
        self._tab_sebelumnya = self.notebook.select()
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_berubah)

        if not self.riwayat_tab.refresh_data():
            self.after(200, lambda: messagebox.showerror(
                "Riwayat Konsultasi",
                "File riwayat tidak dapat dimuat dan TIDAK diubah oleh aplikasi:\n\n"
                + self._pesan_riwayat(), parent=self))

    def _pesan_riwayat(self):
        try:
            data_manager.load_riwayat()
        except DataError as e:
            return str(e)
        return ""

    def _pasang_ikon(self):
        try:
            self._ikon = tk.PhotoImage(file=config.PATH_ICON)
            self.iconphoto(True, self._ikon)
        except tk.TclError:
            pass  # ikon opsional

    # ---- Navigasi ---------------------------------------------------------
    def _on_tab_berubah(self, _event=None):
        terpilih = self.notebook.select()
        if terpilih == str(self.kelola_tab) and not self.admin_aktif:
            self.after_idle(self._cek_akses_tab)
            return
        self._tab_sebelumnya = terpilih

    def _cek_akses_tab(self):
        if self.minta_akses_admin():
            self._tab_sebelumnya = self.notebook.select()
        else:
            self.notebook.select(self._tab_sebelumnya)

    def tampilkan_riwayat(self):
        self.notebook.select(self.riwayat_tab)

    # ---- Konsultasi -------------------------------------------------------
    def jalankan_konsultasi(self, form):
        """Validasi -> inferensi -> simpan riwayat -> tampilkan hasil."""
        try:
            data = validasi.validasi_konsultasi(self.basis, form)
        except ValidasiError as e:
            messagebox.showwarning(
                "Input belum valid",
                "Periksa kembali isian berikut:\n\n- " + "\n- ".join(e.daftar_pesan), parent=self)
            return None
        try:
            proses = inferensi.proses_konsultasi(self.basis, data["jenis_motor"], data["evidence"])
        except ValueError as e:
            messagebox.showerror("Inferensi gagal", str(e), parent=self)
            return None

        waktu = datetime.now()
        self.konsultasi_tab.tampilkan_hasil(proses)
        tersimpan = True
        try:
            riwayat = data_manager.load_riwayat()
            id_konsultasi = data_manager.generate_id_konsultasi(riwayat, waktu)
            record = data_manager.buat_record_riwayat(id_konsultasi, waktu, data["customer"], proses)
            data_manager.tambah_riwayat(record)
        except DataError as e:
            tersimpan = False
            record = data_manager.buat_record_riwayat("(belum tersimpan)", waktu,
                                                      data["customer"], proses)
            messagebox.showerror("Riwayat tidak tersimpan",
                                 f"Hasil konsultasi tidak dapat disimpan:\n\n{e}", parent=self)
        self.riwayat_tab.refresh_data()
        HasilKonsultasiWindow(self, record, tersimpan)
        return record

    # ---- Admin ------------------------------------------------------------
    def _minta_password_baru(self, judul):
        p1 = simpledialog.askstring(
            judul, f"Password baru (minimal {config.PANJANG_MIN_PASSWORD} karakter):",
            show="*", parent=self)
        if p1 is None:
            return None
        p2 = simpledialog.askstring(judul, "Ulangi password baru:", show="*", parent=self)
        if p2 is None:
            return None
        if p1 != p2:
            messagebox.showwarning(judul, "Kedua password tidak sama.", parent=self)
            return None
        return p1

    def _simpan_password(self, judul, password):
        try:
            data_manager.simpan_password_admin(password)
        except (ValueError, DataError) as e:
            messagebox.showwarning(judul, str(e), parent=self)
            return False
        return True

    def minta_akses_admin(self):
        """Minta password admin; kembalikan True bila akses diberikan."""
        if self.admin_aktif:
            return True
        try:
            cfg = data_manager.load_admin_config()
        except DataError as e:
            messagebox.showerror("Akses Admin", str(e), parent=self)
            return False
        if cfg is None:
            if not messagebox.askyesno(
                "Akses Admin", "Password admin belum dibuat. Buat password sekarang?",
                parent=self):
                return False
            password = self._minta_password_baru("Buat Password Admin")
            if password is None or not self._simpan_password("Buat Password Admin", password):
                return False
        else:
            password = simpledialog.askstring("Akses Admin", "Masukkan password admin:",
                                              show="*", parent=self)
            if password is None:
                return False
            if not data_manager.verifikasi_password(password, cfg["password"]):
                messagebox.showwarning("Akses Admin", "Password salah.", parent=self)
                return False
        self.admin_aktif = True
        self.kelola_tab.perbarui_akses()
        return True

    def pastikan_admin(self):
        """Pemeriksaan hak akses di setiap operasi admin."""
        if not self.admin_aktif:
            messagebox.showwarning("Akses ditolak",
                                   "Operasi ini hanya dapat dilakukan oleh admin.", parent=self)
            return False
        return True

    def kunci_admin(self):
        self.admin_aktif = False
        self.kelola_tab.perbarui_akses()

    def ganti_password_admin(self):
        if not self.pastikan_admin():
            return
        password = self._minta_password_baru("Ganti Password Admin")
        if password and self._simpan_password("Ganti Password Admin", password):
            messagebox.showinfo("Ganti Password Admin", "Password admin berhasil diganti.",
                                parent=self)

    def ubah_basis(self, fungsi_ubah, pesan_sukses):
        """Terapkan perubahan pada salinan basis, validasi, lalu simpan.

        Basis aktif hanya diganti bila validasi dan penyimpanan berhasil.
        """
        if not self.pastikan_admin():
            return False
        basis_baru = copy.deepcopy(self.basis)
        try:
            fungsi_ubah(basis_baru)
        except ValueError as e:
            messagebox.showwarning("Perubahan ditolak", str(e), parent=self)
            return False
        kesalahan = validasi.validasi_basis_pengetahuan(basis_baru)
        if kesalahan:
            messagebox.showwarning("Perubahan ditolak",
                                   "Basis pengetahuan menjadi tidak valid:\n\n- "
                                   + "\n- ".join(kesalahan), parent=self)
            return False
        try:
            self.basis = data_manager.save_knowledge_base(basis_baru)
        except DataError as e:
            messagebox.showerror("Gagal menyimpan", str(e), parent=self)
            return False
        self.konsultasi_tab.muat_ulang_faktor()
        self.kelola_tab.refresh_semua()
        messagebox.showinfo("Kelola Pengetahuan",
                            f"{pesan_sukses}\nVersi basis pengetahuan sekarang {self.basis['versi']}.",
                            parent=self)
        return True


if __name__ == "__main__":
    import main

    sys.exit(main.main())
