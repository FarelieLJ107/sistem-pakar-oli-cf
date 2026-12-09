"""Antarmuka desktop (Tkinter/ttk) Sistem Pakar Rekomendasi Oli Sepeda Motor.

Tampilan mengikuti rancangan "Rancangan UI Sistem Pakar Oli Motor"
(tema Dark Black + Cyan). Angka pada rancangan hanya ilustrasi; semua angka
yang tampil di aplikasi berasal dari mesin inferensi.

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

SUBJUDUL_KONSULTASI = ("Isi data customer, lalu pilih kondisi motor dan tingkat keyakinan Anda"
                       f"  ·  Metode {config.IDENTITAS_METODE}")


# ===========================================================================
# Tema
# ===========================================================================
def _tombol(s, nama, bg, fg, border, bg_aktif, tebal=False):
    s.configure(nama, background=bg, foreground=fg, bordercolor=border, lightcolor=bg,
                darkcolor=bg, padding=(16, 7), relief="solid", borderwidth=1,
                font=config.FONT_TEBAL if tebal else config.FONT)
    s.map(nama,
          background=[("disabled", config.TAB_BG), ("pressed", bg_aktif), ("active", bg_aktif)],
          lightcolor=[("pressed", bg_aktif), ("active", bg_aktif)],
          darkcolor=[("pressed", bg_aktif), ("active", bg_aktif)],
          foreground=[("disabled", config.MUTED)])


def terapkan_tema(root):
    """Terapkan tema rancangan (Dark Black + Cyan) berbasis ttk 'clam'."""
    root.configure(bg=config.BG)
    root.option_add("*TCombobox*Listbox.background", config.INPUT)
    root.option_add("*TCombobox*Listbox.foreground", config.TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", config.CYAN)
    root.option_add("*TCombobox*Listbox.selectForeground", config.DARK_TEXT)
    root.option_add("*TCombobox*Listbox.font", config.FONT)

    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(
        ".", background=config.BG, foreground=config.TEXT, fieldbackground=config.INPUT,
        bordercolor=config.BORDER, lightcolor=config.PANEL, darkcolor=config.PANEL,
        troughcolor=config.INPUT, font=config.FONT, selectbackground=config.SELEKSI,
        selectforeground=config.TEXT, insertcolor=config.TEXT, focuscolor=config.CYAN,
    )

    # Satu set gaya untuk setiap permukaan agar latar label/radio/check sama.
    for nama, bg in config.PERMUKAAN.items():
        s.configure(f"{nama}.TFrame", background=bg)
        s.configure(f"{nama}.TLabel", background=bg, foreground=config.TEXT)
        s.configure(f"{nama}.Bold.TLabel", background=bg, foreground=config.TEXT,
                    font=config.FONT_TEBAL)
        s.configure(f"{nama}.Muted.TLabel", background=bg, foreground=config.MUTED)
        s.configure(f"{nama}.Hint.TLabel", background=bg, foreground=config.HINT,
                    font=config.FONT_KECIL)
        s.configure(f"{nama}.Cyan.TLabel", background=bg, foreground=config.CYAN,
                    font=config.FONT_RANK_UTAMA)
        s.configure(f"{nama}.Danger.TLabel", background=bg, foreground=config.DANGER)
        s.configure(f"{nama}.TLabelframe", background=bg, bordercolor=config.BANNER_BORDER,
                    lightcolor=config.BANNER_BORDER, darkcolor=config.BANNER_BORDER,
                    relief="solid", borderwidth=1)
        s.configure(f"{nama}.TLabelframe.Label", background=bg, foreground=config.CYAN,
                    font=config.FONT_LEGEND)
        for jenis in ("TRadiobutton", "TCheckbutton"):
            s.configure(f"{nama}.{jenis}", background=bg, foreground=config.TEXT,
                        indicatorbackground=config.INPUT, indicatorforeground=config.CYAN,
                        upperbordercolor=config.INPUT_BORDER,
                        lowerbordercolor=config.INPUT_BORDER, focuscolor=bg)
            s.map(f"{nama}.{jenis}",
                  background=[("active", bg)],
                  foreground=[("disabled", config.NONAKTIF), ("active", config.CYAN)],
                  indicatorbackground=[("disabled", bg), ("pressed", config.BORDER)],
                  upperbordercolor=[("disabled", config.NONAKTIF)],
                  lowerbordercolor=[("disabled", config.NONAKTIF)])
        s.map(f"{nama}.TCheckbutton",
              indicatorbackground=[("disabled", bg), ("selected", config.CYAN)],
              indicatorforeground=[("selected", config.DARK_TEXT)])

    # LabelFrame bergaya fieldset: di luar garis = warna panel, isi diberi latar sendiri.
    s.configure("Kotak.TLabelframe", background=config.PANEL, bordercolor=config.BANNER_BORDER,
                lightcolor=config.BANNER_BORDER, darkcolor=config.BANNER_BORDER,
                relief="solid", borderwidth=1)
    s.configure("Kotak.TLabelframe.Label", background=config.PANEL, foreground=config.CYAN,
                font=config.FONT_LEGEND)

    # Notebook utama dan subtab admin
    s.configure("TNotebook", background=config.BG, borderwidth=1, bordercolor=config.BORDER,
                lightcolor=config.PANEL, darkcolor=config.PANEL, tabmargins=(12, 8, 12, 0))
    s.configure("TNotebook.Tab", background=config.TAB_BG, foreground=config.TEXT,
                padding=(14, 6), bordercolor=config.BORDER, lightcolor=config.TAB_BG,
                font=config.FONT_TEBAL)
    s.map("TNotebook.Tab",
          background=[("selected", config.CYAN), ("active", config.BORDER)],
          foreground=[("selected", config.DARK_TEXT)],
          bordercolor=[("selected", config.CYAN_BORDER)],
          lightcolor=[("selected", config.CYAN)])
    s.configure("Sub.TNotebook", background=config.PANEL, tabmargins=(0, 0, 0, 0))
    s.configure("Sub.TNotebook.Tab", padding=(12, 5))

    # Tombol
    _tombol(s, "Primary.TButton", config.CYAN, config.DARK_TEXT, config.CYAN_BORDER,
            config.CYAN_HOVER, tebal=True)
    s.map("Primary.TButton", foreground=[("disabled", config.MUTED), ("active", config.DARK_TEXT)])
    _tombol(s, "Secondary.TButton", config.TAB_BG, config.TEXT, config.BORDER, config.BORDER)
    _tombol(s, "TButton", config.TAB_BG, config.TEXT, config.BORDER, config.BORDER)
    _tombol(s, "Dark.TButton", config.INPUT, config.TEXT, config.INPUT_BORDER, config.TAB_BG)
    _tombol(s, "Danger.TButton", config.INPUT, config.DANGER, config.DANGER, "#2A1215")
    s.configure("Kecil.Secondary.TButton", padding=(10, 3), font=config.FONT_KECIL)

    # Input
    s.configure("TEntry", fieldbackground=config.INPUT, foreground=config.TEXT,
                bordercolor=config.INPUT_BORDER, lightcolor=config.INPUT,
                darkcolor=config.INPUT, insertcolor=config.TEXT, padding=(5, 4))
    s.map("TEntry", fieldbackground=[("disabled", config.PANEL)],
          foreground=[("disabled", config.MUTED)],
          bordercolor=[("focus", config.CYAN)], lightcolor=[("focus", config.INPUT)])
    s.configure("TCombobox", fieldbackground=config.INPUT, background=config.INPUT,
                foreground=config.TEXT, arrowcolor=config.TEXT, bordercolor=config.INPUT_BORDER,
                lightcolor=config.INPUT, darkcolor=config.INPUT, padding=(5, 3))
    s.map("TCombobox",
          fieldbackground=[("readonly", config.INPUT), ("disabled", config.PANEL)],
          background=[("active", config.TAB_BG)],
          foreground=[("readonly", config.TEXT), ("disabled", config.MUTED)],
          bordercolor=[("focus", config.CYAN)],
          selectbackground=[("readonly", config.INPUT)],
          selectforeground=[("readonly", config.TEXT)])

    # Tabel
    s.configure("Treeview", background=config.INPUT, fieldbackground=config.INPUT,
                foreground=config.TEXT, rowheight=28, bordercolor=config.INPUT_BORDER,
                lightcolor=config.INPUT, darkcolor=config.INPUT, borderwidth=1)
    s.map("Treeview", background=[("selected", config.SELEKSI)],
          foreground=[("selected", config.TEXT)])
    s.configure("Treeview.Heading", background=config.PANEL_KARTU, foreground=config.TEXT,
                font=config.FONT_TEBAL, bordercolor=config.INPUT_BORDER,
                lightcolor=config.PANEL_KARTU, darkcolor=config.PANEL_KARTU, relief="flat",
                padding=(8, 6))
    s.map("Treeview.Heading", background=[("active", config.TAB_BG)])

    # Progress bar & scrollbar
    for nama, warna in (("Utama", config.CYAN), ("Lain", config.BAR_LAIN)):
        s.configure(f"{nama}.Horizontal.TProgressbar", troughcolor=config.INPUT,
                    background=warna, bordercolor=config.BAR_BORDER, lightcolor=warna,
                    darkcolor=warna, thickness=10)
    for nama in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
        s.configure(nama, background=config.BAR_BORDER, troughcolor="#1C2733",
                    arrowcolor=config.TEXT, bordercolor="#1C2733", lightcolor=config.BAR_BORDER,
                    darkcolor=config.BAR_BORDER, gripcount=0)
        s.map(nama, background=[("active", config.MUTED)])


# ===========================================================================
# Widget bantu
# ===========================================================================
def buat_banner(parent, judul, subjudul=None):
    """Banner judul bergaya rancangan (latar #0E2A33, garis #0E7490, teks tengah)."""
    banner = tk.Frame(parent, bg=config.BANNER, highlightthickness=1,
                      highlightbackground=config.BANNER_BORDER, padx=10, pady=10)
    judul_label = tk.Label(banner, text=judul, bg=config.BANNER, fg=config.TEXT_TERANG,
                           font=config.FONT_JUDUL)
    judul_label.pack()
    sub_label = None
    if subjudul is not None:
        sub_label = tk.Label(banner, text=subjudul, bg=config.BANNER, fg=config.TEXT,
                             font=config.FONT)
        sub_label.pack(pady=(2, 0))
    banner.judul = judul_label
    banner.sub = sub_label
    return banner


def buat_kotak(parent, judul, permukaan, padding=(12, 4, 12, 10), **opsi):
    """LabelFrame bergaya fieldset rancangan. Mengembalikan (labelframe, isi).

    ``isi`` adalah frame berlatar ``permukaan`` tempat widget ditaruh.
    """
    kotak = ttk.Labelframe(parent, text=f" {judul} ", style="Kotak.TLabelframe", padding=1,
                           **opsi)
    isi = ttk.Frame(kotak, style=f"{permukaan}.TFrame", padding=padding)
    isi.pack(fill="both", expand=True)
    return kotak, isi


def buat_header_cyan(parent, judul):
    """Header penuh berwarna cyan untuk jendela pop-up."""
    return tk.Label(parent, text=judul, bg=config.CYAN, fg=config.DARK_TEXT,
                    font=config.FONT_JUDUL, pady=12)


def buat_text(parent, tinggi=10, mono=False, lebar=40, garis=config.INPUT_BORDER):
    """Buat tk.Text read-only + Scrollbar vertikal. Mengembalikan (frame, text)."""
    bingkai = tk.Frame(parent, bg=config.INPUT, highlightthickness=1, highlightbackground=garis)
    teks = tk.Text(
        bingkai, height=tinggi, width=lebar, wrap="word", bg=config.INPUT, fg=config.TEXT,
        insertbackground=config.TEXT, relief="flat", padx=8, pady=6, borderwidth=0,
        font=config.FONT_MONO if mono else config.FONT, highlightthickness=0,
        selectbackground=config.SELEKSI, selectforeground=config.TEXT, state="disabled",
        spacing1=1, spacing3=1,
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
        highlightbackground=config.INPUT_BORDER, highlightcolor=config.CYAN, relief="flat",
        font=config.FONT, activestyle="none", borderwidth=0,
    )


def buat_tabel(parent, kolom, tinggi=None):
    """Treeview + scrollbar di dalam bingkai bergaris. Mengembalikan (bingkai, tree).

    ``kolom`` = daftar (kunci, judul, lebar, rata_isi, rata_judul).
    """
    bingkai = tk.Frame(parent, bg=config.INPUT, highlightthickness=1,
                       highlightbackground=config.INPUT_BORDER)
    tree = ttk.Treeview(bingkai, columns=[k[0] for k in kolom], show="headings",
                        selectmode="browse", height=tinggi or 10)
    for kunci, judul, lebar, rata, rata_judul in kolom:
        tree.heading(kunci, text=judul, anchor=rata_judul)
        tree.column(kunci, width=lebar, minwidth=40, anchor=rata)
    scroll = ttk.Scrollbar(bingkai, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    tree.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    return bingkai, tree


def teks_keyakinan(label, nilai):
    """'Cukup Yakin', 0.6 -> 'Cukup Yakin (0,6)' (format rancangan)."""
    return f"{label} ({inferensi.format_angka(nilai)})"


PILIHAN_KEYAKINAN = tuple(teks_keyakinan(l, n) for l, n in config.SKALA_KEYAKINAN)
LABEL_DARI_PILIHAN = {teks_keyakinan(l, n): l for l, n in config.SKALA_KEYAKINAN}


def jaso_ringkas(kode):
    """['MA', 'MA2'] -> 'JASO MA/MA2'."""
    return "JASO " + "/".join(kode) if kode else ""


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
    for item in data_manager.daftar_intensitas(masukan):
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
    for pesan in hasil.get("peringatan_validasi", []):
        baris.append(f"  Peringatan: {pesan}")
    baris += ["", "LOG PROSES (snapshot saat konsultasi)", penjelasan.get("log_proses", "-")]
    return "\n".join(baris)


# ===========================================================================
# Tab Konsultasi
# ===========================================================================
class KonsultasiTab(ttk.Frame):
    """Form konsultasi: faktor kondisi motor, data customer, dan hasil."""

    def __init__(self, master, app):
        super().__init__(master, style="panel.TFrame", padding=config.PAD)
        self.app = app
        self.var_motor = tk.StringVar()
        self.var_intensitas = tk.StringVar()
        self.var_keyakinan_intensitas = tk.StringVar()
        self.var_nama = tk.StringVar()
        self.var_no_hp = tk.StringVar()
        self.var_merek = tk.StringVar()
        self.var_tanggal = tk.StringVar()
        self.kondisi = {}

        buat_banner(self, config.NAMA_APLIKASI, SUBJUDUL_KONSULTASI).pack(fill="x")

        atas = ttk.Frame(self, style="panel.TFrame")
        atas.pack(fill="x", pady=(config.PAD, 0))
        atas.columnconfigure(0, weight=1)
        atas.columnconfigure(1, weight=0, minsize=280)
        self._bangun_faktor(atas)
        self._bangun_customer(atas)

        tombol = ttk.Frame(self, style="panel.TFrame")
        tombol.pack(fill="x", pady=(config.PAD, 0))
        ttk.Button(tombol, text="Jalankan Konsultasi", style="Primary.TButton",
                   command=self._jalankan).pack(side="left")
        ttk.Button(tombol, text="Reset Form", style="Secondary.TButton",
                   command=self.reset_form).pack(side="left", padx=(config.PAD, 0))

        self._bangun_hasil()
        self.muat_ulang_faktor()
        self._perbarui_jam()

    # ---- Pembangunan widget ------------------------------------------------
    def _bangun_faktor(self, parent):
        kotak, self.isi_faktor = buat_kotak(parent, "Faktor Kondisi Motor", "faktor")
        kotak.grid(row=0, column=0, sticky="nsew", padx=(0, config.PAD))

    def _bangun_customer(self, parent):
        kotak, frame = buat_kotak(parent, "Data Customer", "kartu")
        kotak.grid(row=0, column=1, sticky="nsew")
        for label, var in (("Nama Customer", self.var_nama), ("No. HP", self.var_no_hp),
                           ("Merek / Tipe Motor", self.var_merek)):
            ttk.Label(frame, text=label, style="kartu.TLabel").pack(anchor="w", pady=(4, 2))
            ttk.Entry(frame, textvariable=var, width=32).pack(fill="x")
        ttk.Label(frame, text="Tanggal konsultasi diisi otomatis", style="kartu.Hint.TLabel").pack(
            anchor="w", pady=(10, 0))
        ttk.Label(frame, textvariable=self.var_tanggal, style="kartu.Hint.TLabel").pack(anchor="w")

    def _bangun_hasil(self):
        kotak, frame = buat_kotak(self, "Hasil Konsultasi", "banner", padding=(12, 2, 12, 10))
        kotak.pack(fill="both", expand=True, pady=(config.PAD, 0))
        ttk.Label(frame, text="Log Proses:", style="banner.Bold.TLabel").pack(anchor="w", pady=(0, 3))
        bingkai_log, self.text_log = buat_text(frame, tinggi=6, mono=True)
        bingkai_log.pack(fill="both", expand=True)
        ttk.Label(frame, text="Kesimpulan:", style="banner.Bold.TLabel").pack(anchor="w", pady=(6, 3))
        bingkai_kes, self.text_kesimpulan = buat_text(frame, tinggi=4)
        bingkai_kes.pack(fill="x")

    def _judul_bagian(self, teks, petunjuk, garis):
        isi = self.isi_faktor
        if garis:
            tk.Frame(isi, bg=config.SEPARATOR, height=1).pack(fill="x", pady=(6, 6))
        baris = ttk.Frame(isi, style="faktor.TFrame")
        baris.pack(fill="x")
        ttk.Label(baris, text=teks, style="faktor.Bold.TLabel").pack(side="left")
        ttk.Label(baris, text=f" ({petunjuk})", style="faktor.Muted.TLabel").pack(side="left")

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

        # A. Jenis motor
        self._judul_bagian("A. Jenis Motor",
                           "pilih satu · CF pengguna otomatis 1,0 · menentukan JASO", garis=False)
        baris = ttk.Frame(self.isi_faktor, style="faktor.TFrame")
        baris.pack(fill="x", pady=(4, 0))
        for f in per_kategori[config.KATEGORI_JENIS_MOTOR]:
            ttk.Radiobutton(baris, text=f["nama"], value=f["id"], variable=self.var_motor,
                            style="faktor.TRadiobutton").pack(side="left", padx=(4, 28))

        # B. Intensitas
        self._judul_bagian("B. Intensitas Penggunaan", "pilih satu", garis=True)
        baris = ttk.Frame(self.isi_faktor, style="faktor.TFrame")
        baris.pack(fill="x", pady=(4, 0))
        for f in per_kategori[config.KATEGORI_INTENSITAS]:
            ttk.Radiobutton(baris, text=f["nama"], value=f["id"], variable=self.var_intensitas,
                            style="faktor.TRadiobutton").pack(side="left", padx=(4, 28))
        ttk.Combobox(baris, textvariable=self.var_keyakinan_intensitas, state="readonly",
                     values=PILIHAN_KEYAKINAN, width=19).pack(side="right")
        ttk.Label(baris, text="Keyakinan", style="faktor.TLabel").pack(side="right", padx=(0, 6))

        # C. Kondisi mesin (grid 2 kolom)
        self._judul_bagian("C. Kondisi Mesin", "boleh lebih dari satu · Normal eksklusif",
                           garis=True)
        grid = ttk.Frame(self.isi_faktor, style="faktor.TFrame")
        grid.pack(fill="x", pady=(4, 0))
        grid.columnconfigure(0, weight=1, uniform="kondisi")
        grid.columnconfigure(1, weight=1, uniform="kondisi")
        for nomor, f in enumerate(per_kategori[config.KATEGORI_KONDISI]):
            sel = ttk.Frame(grid, style="faktor.TFrame")
            sel.grid(row=nomor // 2, column=nomor % 2, sticky="ew",
                     padx=(0, 20 if nomor % 2 == 0 else 0), pady=1)
            var = tk.BooleanVar(value=False)
            var_yakin = tk.StringVar()
            cek = ttk.Checkbutton(sel, text=f["nama"], variable=var, style="faktor.TCheckbutton",
                                  command=lambda fid=f["id"]: self._on_kondisi(fid))
            cek.pack(side="left", padx=(4, 0), pady=3)
            combo = ttk.Combobox(sel, textvariable=var_yakin, state="readonly",
                                 values=PILIHAN_KEYAKINAN, width=19)
            self.kondisi[f["id"]] = {"faktor": f, "var": var, "var_keyakinan": var_yakin,
                                     "combo": combo, "cek": cek}
        self._perbarui_kondisi()

    # ---- Perilaku form ----------------------------------------------------
    def _on_kondisi(self, id_faktor):
        """Normal eksklusif: memilih Normal melepas kondisi lain, dan sebaliknya."""
        data = self.kondisi[id_faktor]
        if data["var"].get():
            eksklusif = data["faktor"]["tipe_input"] == "exclusive"
            for lain_id, lain in self.kondisi.items():
                lain_eksklusif = lain["faktor"]["tipe_input"] == "exclusive"
                if lain_id != id_faktor and (eksklusif or lain_eksklusif):
                    lain["var"].set(False)
                    lain["var_keyakinan"].set("")
        else:
            data["var_keyakinan"].set("")
        self._perbarui_kondisi()

    def _perbarui_kondisi(self):
        """Combobox keyakinan hanya tampil untuk kondisi yang dicentang."""
        for data in self.kondisi.values():
            if data["var"].get():
                data["combo"].pack(side="right")
            else:
                data["combo"].pack_forget()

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
            "keyakinan_intensitas": LABEL_DARI_PILIHAN.get(self.var_keyakinan_intensitas.get()),
            "kondisi_mesin": {
                fid: LABEL_DARI_PILIHAN.get(d["var_keyakinan"].get())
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
            data["var"].set(False)
            data["var_keyakinan"].set("")
        self._perbarui_kondisi()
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

    LEBAR_TEKS = 480

    def __init__(self, app, record, tersimpan=True):
        super().__init__(app)
        self.app = app
        self.title("Hasil Konsultasi")
        self.geometry(config.UKURAN_HASIL)
        self.configure(bg=config.INPUT, highlightthickness=1,
                       highlightbackground=config.INPUT_BORDER)
        self.transient(app)

        buat_header_cyan(self, "HASIL KONSULTASI").pack(fill="x")
        isi = ttk.Frame(self, style="panel.TFrame", padding=(20, 16))
        isi.pack(fill="both", expand=True)
        if not tersimpan:
            ttk.Label(isi, text="Catatan: konsultasi ini BELUM tersimpan ke riwayat.",
                      style="panel.Danger.TLabel").pack(anchor="w", pady=(0, 8))

        tombol = ttk.Frame(isi, style="panel.TFrame")
        tombol.pack(side="bottom", pady=(12, 0))
        ttk.Button(tombol, text="Lihat Riwayat", style="Secondary.TButton",
                   command=self._lihat_riwayat).pack(side="left", padx=(0, config.PAD))
        ttk.Button(tombol, text="Tutup", style="Primary.TButton", width=10,
                   command=self.destroy).pack(side="left")

        # Isi dapat digulir agar peringatan atau saran panjang tidak terpotong.
        area = ttk.Frame(isi, style="panel.TFrame")
        area.pack(fill="both", expand=True)
        kanvas = tk.Canvas(area, bg=config.PANEL, highlightthickness=0, bd=0)
        gulir = ttk.Scrollbar(area, orient="vertical", command=kanvas.yview)
        konten = ttk.Frame(kanvas, style="panel.TFrame")
        jendela = kanvas.create_window(0, 0, window=konten, anchor="nw")
        kanvas.configure(yscrollcommand=gulir.set)

        def _atur_ukuran(_event=None):
            kanvas.itemconfigure(jendela, width=kanvas.winfo_width())
            kanvas.configure(scrollregion=kanvas.bbox("all"))
            if konten.winfo_reqheight() > kanvas.winfo_height():
                gulir.pack(side="right", fill="y", padx=(6, 0))
            else:
                gulir.pack_forget()

        konten.bind("<Configure>", _atur_ukuran)
        kanvas.bind("<Configure>", _atur_ukuran)
        kanvas.bind("<Enter>", lambda _e: kanvas.bind_all(
            "<MouseWheel>", lambda e: kanvas.yview_scroll(int(-e.delta / 120), "units")))
        kanvas.bind("<Leave>", lambda _e: kanvas.unbind_all("<MouseWheel>"))
        kanvas.pack(side="left", fill="both", expand=True)

        self._bagian_customer(konten, record)
        self._bagian_ranking(konten, record)
        self._bagian_saran(konten, record)
        self.focus_set()

    def _bagian_customer(self, parent, record):
        kotak, frame = buat_kotak(parent, "Data Customer", "kartu", padding=(14, 4, 14, 12))
        kotak.pack(fill="x")
        customer = record.get("customer", {})
        motor = record.get("input", {}).get("jenis_motor", "-")
        for teks in (
            f"Nama: {customer.get('nama', '-')}",
            f"No. HP: {customer.get('no_hp', '-')}",
            f"Motor: {customer.get('merek_tipe_motor', '-')} · {motor}",
            f"Tanggal: {record.get('tanggal', '-')}",
        ):
            ttk.Label(frame, text=teks, style="kartu.TLabel").pack(anchor="w", pady=1)

    def _bagian_ranking(self, parent, record):
        kotak, frame = buat_kotak(parent, "Rekomendasi Oli", "faktor", padding=(14, 4, 14, 12))
        kotak.pack(fill="x", pady=(14, 0))
        hasil = record.get("hasil", {})
        peringkat = hasil.get("peringkat", [])
        if not peringkat:
            ttk.Label(frame, style="faktor.Danger.TLabel", wraplength=self.LEBAR_TEKS,
                      text="Sistem belum dapat memberikan rekomendasi. Periksa buku manual "
                           "kendaraan atau konsultasikan dengan teknisi.").pack(anchor="w")
        for p in peringkat:
            utama = p["peringkat"] == 1
            baris = ttk.Frame(frame, style="faktor.TFrame")
            baris.pack(fill="x", pady=(2 if utama else 8, 3))
            gaya = "faktor.Cyan.TLabel" if utama else "faktor.TLabel"
            jaso = jaso_ringkas(p.get("spesifikasi_cocok", []))
            ttk.Label(baris, text=f"{p['peringkat']}. {p['jenis_oli']}"
                      + (f" · {jaso}" if jaso else ""), style=gaya).pack(side="left")
            ttk.Label(baris, text=inferensi.format_persen(p["cf_akhir"]), style=gaya).pack(
                side="right")
            ttk.Progressbar(frame, style=("Utama" if utama else "Lain")
                            + ".Horizontal.TProgressbar",
                            maximum=100, value=p["persentase"]).pack(fill="x")
        for t in hasil.get("tereliminasi", []):
            ttk.Label(frame, style="faktor.Muted.TLabel", wraplength=self.LEBAR_TEKS,
                      text=f"Tidak layak: {t['jenis_oli']} - {t['alasan']}").pack(
                anchor="w", pady=(6, 0))
        for pesan in hasil.get("peringatan_validasi", []):
            ttk.Label(frame, style="faktor.Danger.TLabel", wraplength=self.LEBAR_TEKS,
                      text=f"Peringatan: {pesan}").pack(anchor="w", pady=(6, 0))
        ttk.Label(frame, style="faktor.Muted.TLabel", wraplength=self.LEBAR_TEKS,
                  text="Nilai CF adalah tingkat keyakinan berdasarkan basis pengetahuan, "
                       "bukan probabilitas atau jaminan kecocokan produk.").pack(
            anchor="w", pady=(8, 0))

    def _bagian_saran(self, parent, record):
        kotak, frame = buat_kotak(parent, "Saran", "kartu", padding=(14, 4, 14, 12))
        kotak.pack(fill="x", pady=(14, 0))
        hasil = record.get("hasil", {})
        saran = hasil.get("saran", {})
        masukan = record.get("input", {})
        dasar = [masukan.get("jenis_motor", "-")]
        dasar += [i.get("nilai") for i in data_manager.daftar_intensitas(masukan)]
        dasar += [k.get("nilai") for k in masukan.get("kondisi_mesin", [])]
        baris = [f"Spesifikasi: {saran.get('spesifikasi_jaso') or hasil.get('spesifikasi', '-')}"]
        if saran:
            baris += [
                f"Kekentalan: {saran.get('kekentalan_sae') or '-'}",
                f"Interval ganti oli: {saran.get('interval_penggantian') or '-'}",
            ]
        baris.append(f"Dasar penalaran: {', '.join(dasar)} (lihat Log Proses)")
        if saran.get("tips"):
            baris.append(f"Tips: {saran['tips'][0]}")
        for teks in baris:
            ttk.Label(frame, text=teks, style="kartu.TLabel", wraplength=self.LEBAR_TEKS).pack(
                anchor="w", pady=2)

    def _lihat_riwayat(self):
        self.app.tampilkan_riwayat()
        self.destroy()


class DetailRiwayatWindow(tk.Toplevel):
    """Jendela detail lengkap satu riwayat konsultasi."""

    def __init__(self, app, record):
        super().__init__(app)
        self.title(f"Detail Konsultasi {record.get('id', '')}")
        self.geometry(config.UKURAN_DETAIL)
        self.configure(bg=config.INPUT)
        self.transient(app)
        buat_header_cyan(self, "DETAIL KONSULTASI").pack(fill="x")
        isi = ttk.Frame(self, style="panel.TFrame", padding=(20, 16))
        isi.pack(fill="both", expand=True)
        tombol = ttk.Frame(isi, style="panel.TFrame")
        tombol.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Button(tombol, text="Tutup", style="Primary.TButton", width=10,
                   command=self.destroy).pack()
        bingkai, text = buat_text(isi, tinggi=20, mono=True)
        bingkai.pack(fill="both", expand=True)
        isi_text(text, format_detail_riwayat(record))


# ===========================================================================
# Tab Riwayat Konsultasi
# ===========================================================================
class RiwayatTab(ttk.Frame):
    KOLOM = (
        ("tanggal", "Tanggal", 130, "w", "center"),
        ("nama", "Nama Customer", 170, "w", "center"),
        ("no_hp", "No. HP", 110, "w", "center"),
        ("merek", "Merek / Tipe", 150, "w", "center"),
        ("jenis", "Jenis Motor", 110, "w", "center"),
        ("rekomendasi", "Rekomendasi", 200, "w", "center"),
        ("keyakinan", "Keyakinan", 100, "e", "center"),
    )

    def __init__(self, master, app):
        super().__init__(master, style="panel.TFrame", padding=config.PAD)
        self.app = app
        self._data = {}

        buat_banner(self, "Riwayat Konsultasi").pack(fill="x")

        bawah = ttk.Frame(self, style="panel.TFrame")
        bawah.pack(side="bottom", fill="x", pady=(config.PAD, 0))
        ttk.Button(bawah, text="Lihat Detail", style="Primary.TButton",
                   command=self.lihat_detail).pack(side="left")
        ttk.Button(bawah, text="Hapus Riwayat", style="Danger.TButton",
                   command=self.hapus).pack(side="left", padx=(config.PAD, 0))
        self.var_status = tk.StringVar()
        self.label_status = ttk.Label(bawah, textvariable=self.var_status,
                                      style="panel.Muted.TLabel")
        self.label_status.pack(side="right")

        bingkai, self.tree = buat_tabel(self, self.KOLOM)
        bingkai.pack(fill="both", expand=True, pady=(config.PAD, 0))
        self.tree.bind("<Double-1>", lambda _e: self.lihat_detail())
        self.label_kosong = tk.Label(bingkai, bg=config.INPUT, fg=config.MUTED, font=config.FONT)

    def _tampilkan_kosong(self, teks, warna):
        self.label_kosong.configure(text=teks, fg=warna)
        self.label_kosong.place(relx=0.5, rely=0.5, anchor="center")

    def refresh_data(self):
        """Muat ulang riwayat dari JSON; terbaru di atas."""
        self.tree.delete(*self.tree.get_children())
        self._data = {}
        try:
            riwayat = data_manager.load_riwayat()
        except DataError as e:
            self.var_status.set("Riwayat tidak dapat dimuat")
            self.label_status.configure(style="panel.Danger.TLabel")
            self._tampilkan_kosong(str(e).splitlines()[0], config.DANGER)
            return False
        urut = sorted(riwayat, key=lambda r: (r.get("tanggal", ""), r.get("id", "")),
                      reverse=True)
        for r in urut:
            peringkat = r.get("hasil", {}).get("peringkat", [])
            utama = peringkat[0] if peringkat else None
            customer = r.get("customer", {})
            if utama:
                jaso = jaso_ringkas(utama.get("spesifikasi_cocok", []))
                rekomendasi = f"{utama['jenis_oli']} {jaso}".strip()
            else:
                rekomendasi = "Tidak ada rekomendasi"
            self.tree.insert("", "end", iid=r["id"], values=(
                r.get("tanggal", "-"), customer.get("nama", "-"), customer.get("no_hp", "-"),
                customer.get("merek_tipe_motor", "-"), r.get("input", {}).get("jenis_motor", "-"),
                rekomendasi, inferensi.format_persen(utama["cf_akhir"]) if utama else "-",
            ))
            self._data[r["id"]] = r
        self.var_status.set(f"Total: {len(urut)} konsultasi")
        self.label_status.configure(style="panel.Muted.TLabel")
        if urut:
            self.label_kosong.place_forget()
        else:
            self._tampilkan_kosong(
                "Belum ada riwayat. Baris baru ditambahkan otomatis setiap konsultasi selesai "
                "(dibaca dari riwayat_konsultasi.json)", config.MUTED)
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
# (tag, isi). Tag "garis" menyisipkan garis pemisah 340 piksel seperti rancangan.
INFO_OLI = (
    ("isi", "Oli mesin berfungsi melumasi, membantu mendinginkan, membersihkan, dan melindungi "
            "komponen mesin dari keausan. Pemilihan oli yang tepat bergantung pada jenis motor, "
            "pola pemakaian, kondisi mesin, dan rekomendasi pabrikan kendaraan."),
    ("garis", ""),
    ("h", "JENIS OLI BERDASARKAN BAHAN DASAR:"),
    ("item", "1. OLI MINERAL"),
    ("indent", "Berbahan dasar minyak bumi hasil penyulingan; umumnya harga lebih terjangkau, "
               "ketahanan terhadap suhu tinggi dan oksidasi umumnya lebih rendah dibanding oli "
               "sintetis."),
    ("item", "2. OLI SEMI-SINTETIS"),
    ("indent", "Campuran bahan dasar mineral dan sintetis; karakteristiknya di antara keduanya, "
               "komposisi berbeda-beda antarproduk."),
    ("item", "3. OLI SINTETIS"),
    ("indent", "Bahan dasar hasil proses kimia/rekayasa (mis. PAO, ester, atau hydrocracking); "
               "umumnya lebih stabil pada suhu tinggi dan lebih tahan oksidasi, harga lebih "
               "tinggi."),
    ("indent", "Catatan: jenis bahan dasar tidak menentukan spesifikasi JASO; spesifikasi "
               "tertera pada kemasan produk."),
    ("garis", ""),
    ("h", "SPESIFIKASI JASO (JASO T903):"),
    ("item", "• JASO MA / MA1 / MA2 : motor 4-tak berkopling basah yang terendam oli mesin "
             "(umumnya bebek, sport, transmisi manual). MA2 memiliki tingkat gesek lebih tinggi "
             "daripada MA1."),
    ("item", "• JASO MB : motor 4-tak yang koplingnya tidak terendam oli mesin (umumnya matic/"
             "CVT); gesekan lebih rendah sehingga tidak dianjurkan untuk kopling basah."),
    ("item", "• Utamakan spesifikasi yang tertulis di buku manual kendaraan."),
    ("garis", ""),
    ("h", "KEKENTALAN SAE (SAE J300):"),
    ("item", "• Contoh 10W-30: angka sebelum W (winter) = kekentalan saat dingin; makin kecil, "
             "makin mudah mengalir ketika mesin dingin."),
    ("item", "• Angka setelahnya = kekentalan pada suhu kerja mesin; makin besar, makin kental."),
    ("item", "• Pilih kekentalan sesuai buku manual kendaraan."),
    ("garis", ""),
    ("h", "TIPS PERAWATAN:"),
    ("item", "• Ikuti kekentalan (SAE) dan spesifikasi JASO di buku manual motor."),
    ("item", "• Ganti oli sesuai interval di buku manual (jarak tempuh atau waktu, mana yang "
             "lebih dahulu tercapai)."),
    ("item", "• Periksa level oli secara berkala dengan prosedur buku manual."),
    ("item", "• Periksa kondisi oli: warna sangat gelap, bau terbakar, atau partikel dapat "
             "menjadi tanda oli perlu diganti atau mesin perlu diperiksa."),
    ("garis", ""),
    ("h", "CATATAN SISTEM PAKAR:"),
    ("item", "Nilai Certainty Factor (CF) adalah tingkat keyakinan berdasarkan basis pengetahuan, "
             "bukan probabilitas ilmiah, jaminan kualitas oli, atau jaminan bahwa produk "
             "tertentu pasti cocok. Nilai CF pakar pada prototype ini masih contoh."),
)


class InfoOliTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master, style="panel.TFrame", padding=config.PAD)
        self.app = app
        buat_banner(self, "Informasi Oli Sepeda Motor").pack(fill="x")
        bingkai, self.text = buat_text(self, tinggi=30, garis=config.BORDER)
        bingkai.pack(fill="both", expand=True, pady=(config.PAD, 0))
        self.text.configure(padx=16, pady=12, font=config.FONT_INFO, spacing3=3)
        self.text.tag_configure("h", font=(config.FONT_FAMILY, 10, "bold"), spacing1=8)
        self.text.tag_configure("item", spacing1=3)
        self.text.tag_configure("indent", lmargin1=14, lmargin2=14, spacing3=4)
        self.text.configure(state="normal")
        for tag, isi in INFO_OLI:
            if tag == "garis":
                self.text.window_create("end", window=tk.Frame(
                    self.text, width=340, height=1, bg=config.BAR_BORDER), pady=8)
                self.text.insert("end", "\n")
            else:
                self.text.insert("end", isi + "\n", tag)
        self.text.configure(state="disabled")


# ===========================================================================
# Tab Kelola Pengetahuan (admin)
# ===========================================================================
class _PanelCrud(ttk.Frame):
    """Kerangka subtab CRUD: tabel di kiri, form bertumpuk di kanan."""

    KOLOM = ()
    JUDUL_DAFTAR = "Daftar"
    JUDUL_FORM = "Form"
    CATATAN_DAFTAR = ""
    CATATAN_FORM = ""

    def __init__(self, master, app):
        super().__init__(master, style="panel.TFrame", padding=(0, config.PAD, 0, 0))
        self.app = app
        self.id_terpilih = None

        kotak_form, self.form = buat_kotak(self, self.JUDUL_FORM, "kartu", width=300)
        kotak_form.pack(side="right", fill="y", padx=(config.PAD, 0))
        kotak_form.pack_propagate(False)
        self._bangun_form()

        tombol = ttk.Frame(self.form, style="kartu.TFrame")
        tombol.pack(fill="x", pady=(8, 0))
        for kolom, (teks, gaya, perintah) in enumerate((
            ("Tambah", "Primary.TButton", self.tambah),
            ("Edit", "Dark.TButton", self.ubah),
            ("Hapus", "Danger.TButton", self.hapus),
        )):
            tombol.columnconfigure(kolom, weight=1, uniform="tombol")
            ttk.Button(tombol, text=teks, style=gaya, command=perintah, padding=(4, 5)).grid(
                row=0, column=kolom, sticky="ew", padx=(0 if kolom == 0 else 6, 0))
        ttk.Button(tombol, text="Bersihkan Form", style="Secondary.TButton", padding=(4, 3),
                   command=self.bersihkan).grid(row=1, column=0, columnspan=3, sticky="ew",
                                                pady=(6, 0))
        ttk.Label(self.form, text=self.CATATAN_FORM, style="kartu.Hint.TLabel",
                  wraplength=270).pack(anchor="w", pady=(8, 0))

        kotak_daftar, daftar = buat_kotak(self, self.JUDUL_DAFTAR, "faktor")
        kotak_daftar.pack(side="left", fill="both", expand=True)
        ttk.Label(daftar, text=self.CATATAN_DAFTAR, style="faktor.Muted.TLabel",
                  wraplength=640).pack(side="bottom", anchor="w", pady=(6, 0))
        bingkai, self.tree = buat_tabel(daftar, self.KOLOM)
        bingkai.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_pilih)

    def _label(self, teks):
        ttk.Label(self.form, text=teks, style="kartu.TLabel").pack(anchor="w", pady=(4, 1))

    def _baris_entry(self, label, var):
        self._label(label)
        entry = ttk.Entry(self.form, textvariable=var)
        entry.pack(fill="x")
        return entry

    def _baris_combo(self, label, var, nilai):
        self._label(label)
        combo = ttk.Combobox(self.form, textvariable=var, values=nilai, state="readonly")
        combo.pack(fill="x")
        return combo

    def _baris_ganda(self, kiri, kanan):
        """Dua isian bersebelahan; ``kiri``/``kanan`` = (label, var, nilai combo atau None)."""
        baris = ttk.Frame(self.form, style="kartu.TFrame")
        baris.pack(fill="x")
        for kolom, (label, var, nilai) in enumerate((kiri, kanan)):
            baris.columnconfigure(kolom, weight=2 if kolom == 0 else 3, uniform="ganda")
            ttk.Label(baris, text=label, style="kartu.TLabel").grid(
                row=0, column=kolom, sticky="w", pady=(4, 1), padx=(0 if kolom == 0 else 6, 0))
            if nilai is None:
                widget = ttk.Entry(baris, textvariable=var, width=10)
            else:
                widget = ttk.Combobox(baris, textvariable=var, values=nilai, state="readonly",
                                      width=10)
            widget.grid(row=1, column=kolom, sticky="ew", padx=(0 if kolom == 0 else 6, 0))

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
                "Kode tidak dapat diubah. Untuk mengganti kode, hapus data lalu tambahkan baru.",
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

    def _bersihkan_pilihan(self):
        self.id_terpilih = None
        self.tree.selection_remove(*self.tree.selection())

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
    KOLOM = (("id", "Kode", 60, "w", "w"), ("nama", "Nama", 140, "w", "w"),
             ("kategori", "Kategori", 150, "w", "w"), ("tipe", "Tipe Input", 90, "w", "w"),
             ("jaso", "JASO", 100, "w", "w"))
    JUDUL_DAFTAR = "Daftar Faktor"
    JUDUL_FORM = "Tambah / Edit Faktor"
    CATATAN_DAFTAR = ("Jenis motor hanya menentukan spesifikasi JASO dan tidak dipakai sebagai "
                      "evidence CF. Faktor yang masih dipakai aturan tidak dapat dihapus.")
    CATATAN_FORM = ("Tersimpan ke knowledge_base.json. JASO hanya untuk kategori Jenis Motor, "
                    "pisahkan dengan koma (contoh: MA, MA2).")

    def _bangun_form(self):
        self.var_id, self.var_nama = tk.StringVar(), tk.StringVar()
        self.var_kategori, self.var_tipe, self.var_jaso = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self._baris_entry("Kode Faktor", self.var_id)
        self._baris_entry("Nama", self.var_nama)
        self.combo_kategori = self._baris_combo(
            "Kategori", self.var_kategori, [config.LABEL_KATEGORI[k] for k in config.KATEGORI_FAKTOR])
        self.combo_kategori.bind("<<ComboboxSelected>>", lambda _e: self._sesuaikan_kategori())
        self.combo_tipe = self._baris_combo("Tipe Input", self.var_tipe, [])
        self.entry_jaso = self._baris_entry("Spesifikasi JASO (jenis motor)", self.var_jaso)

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
            raise ValueError("Kode dan Nama faktor wajib diisi.")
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
            raise ValueError(f"Kode {data['id']} sudah digunakan.")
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
        self.entry_jaso.state(["!disabled"])
        self._bersihkan_pilihan()


class RekomendasiPanel(_PanelCrud):
    KOLOM = (("id", "Kode", 55, "w", "w"), ("jenis", "Jenis Oli", 130, "w", "w"),
             ("jaso", "JASO", 100, "w", "w"), ("sae", "SAE", 130, "w", "w"),
             ("interval", "Interval", 130, "w", "w"), ("status", "Status", 110, "w", "w"))
    JUDUL_DAFTAR = "Daftar Rekomendasi"
    JUDUL_FORM = "Tambah / Edit Rekomendasi"
    CATATAN_DAFTAR = ("spesifikasi_jaso, SAE, dan interval masih nilai contoh, belum diverifikasi "
                      "pakar. JASO ditentukan oleh produk, bukan jenis bahan dasar oli.")
    CATATAN_FORM = "JASO dipisah koma (MA, MA1, MA2, MB). SAE/interval dari manual atau pakar."

    def _bangun_form(self):
        self.var_id, self.var_jenis, self.var_jaso = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.var_sae, self.var_interval = tk.StringVar(), tk.StringVar()
        self.var_info, self.var_ket = tk.StringVar(), tk.StringVar()
        self.var_status = tk.StringVar(value=config.STATUS_BELUM_VALID)
        self._baris_entry("Kode Rekomendasi", self.var_id)
        self._baris_entry("Jenis Oli", self.var_jenis)
        self._baris_ganda(("Spesifikasi JASO", self.var_jaso, None),
                          ("Status validasi", self.var_status, config.STATUS_VALIDASI))
        self._baris_entry("Kekentalan SAE", self.var_sae)
        self._baris_entry("Interval Penggantian", self.var_interval)
        self._baris_entry("Informasi", self.var_info)
        self._baris_entry("Keterangan", self.var_ket)

    def data_tree(self):
        return [(r["id"], r["jenis_oli"], ", ".join(r["spesifikasi_jaso"]),
                 r.get("kekentalan_sae", ""), r.get("interval_penggantian", ""),
                 validasi.status_validasi(r))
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
        self.var_status.set(validasi.status_validasi(r))

    def baca_form(self):
        id_rek, jenis = self._id_form(), self.var_jenis.get().strip()
        if not id_rek or not jenis:
            raise ValueError("Kode dan Jenis Oli wajib diisi.")
        return {
            "id": id_rek, "jenis_oli": jenis,
            "spesifikasi_jaso": validasi.parse_daftar_jaso(self.var_jaso.get()),
            "kekentalan_sae": self.var_sae.get().strip(),
            "interval_penggantian": self.var_interval.get().strip(),
            "informasi": self.var_info.get().strip(),
            "keterangan": self.var_ket.get().strip(),
            "status_validasi": self.var_status.get() or config.STATUS_BELUM_VALID,
        }

    def tambah_ke(self, basis, data):
        if any(r["id"] == data["id"] for r in basis["rekomendasi"]):
            raise ValueError(f"Kode {data['id']} sudah digunakan.")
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
        self.var_status.set(config.STATUS_BELUM_VALID)
        self._bersihkan_pilihan()


class AturanPanel(_PanelCrud):
    KOLOM = (("id", "Kode", 55, "w", "w"), ("aturan", "Aturan", 470, "w", "w"),
             ("status", "Status", 120, "w", "w"))
    JUDUL_DAFTAR = "Aturan IF–THEN"
    JUDUL_FORM = "Tambah / Edit Aturan"
    CATATAN_DAFTAR = ("Nilai CF pakar masih contoh; ubah status menjadi \"tervalidasi\" hanya "
                      "setelah dikonfirmasi pakar (mekanik). Jenis motor tidak dipakai sebagai "
                      "kondisi IF karena hanya menentukan JASO.")
    CATATAN_FORM = ("CF di luar 0–1 atau kode ganda ditolak. "
                    "AND: CF(E) = minimum; OR: CF(E) = maksimum.")

    def _bangun_form(self):
        self.var_id, self.var_operator = tk.StringVar(), tk.StringVar(value="AND")
        self.var_then, self.var_cf, self.var_ket = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.var_status = tk.StringVar(value=config.STATUS_BELUM_VALID)
        self._baris_entry("Kode Aturan", self.var_id)
        self._label("Faktor (IF) — klik untuk memilih satu/lebih")
        self.list_kondisi = buat_listbox(self.form, tinggi=4)
        self.list_kondisi.pack(fill="x")
        self.combo_then = self._baris_combo("Rekomendasi (THEN)", self.var_then, [])
        # CF pakar memakai skala keyakinan yang sama dengan CF user; angka 0–1 tetap
        # dapat diketik untuk nilai di luar skala.
        self._baris_combo("CF Pakar (skala keyakinan)", self.var_cf,
                          PILIHAN_KEYAKINAN).configure(state="normal")
        self._baris_ganda(("Operator", self.var_operator, config.OPERATOR_ATURAN),
                          ("Status validasi", self.var_status, config.STATUS_VALIDASI))
        self._baris_entry("Keterangan / sumber", self.var_ket)
        self._id_kondisi = []

    def segarkan_pilihan(self):
        basis = self.app.basis
        self._id_kondisi = [f["id"] for f in basis["faktor"]
                            if f["kategori"] != config.KATEGORI_JENIS_MOTOR]
        faktor = {f["id"]: f for f in basis["faktor"]}
        self.list_kondisi.delete(0, "end")
        for fid in self._id_kondisi:
            self.list_kondisi.insert("end", f"{fid} {faktor[fid]['nama']}")
        self.combo_then.configure(
            values=[f"{r['id']} {r['jenis_oli']}" for r in basis["rekomendasi"]])
        if self.id_terpilih:
            self.isi_form(self.id_terpilih)

    def data_tree(self):
        basis = self.app.basis
        faktor = {f["id"]: f["nama"] for f in basis["faktor"]}
        nama_rek = {r["id"]: r["jenis_oli"] for r in basis["rekomendasi"]}
        hasil = []
        for a in basis["aturan"]:
            kondisi = f" {a['operator']} ".join(faktor.get(fid, fid) for fid in a["kondisi"])
            hasil.append((a["id"],
                          f"IF {kondisi} THEN {nama_rek.get(a['then'], a['then'])} "
                          f"CF_pakar = {inferensi.format_angka(a['cf_pakar'])}",
                          validasi.status_validasi(a)))
        return hasil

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
        self.var_then.set(f"{a['then']} {nama_rek.get(a['then'], '')}")
        label = validasi.label_keyakinan(a["cf_pakar"])
        self.var_cf.set(teks_keyakinan(label, a["cf_pakar"]) if label
                        else inferensi.format_angka(a["cf_pakar"]))
        self.var_ket.set(a.get("keterangan", ""))
        self.var_status.set(validasi.status_validasi(a))

    def baca_form(self):
        id_aturan = self._id_form()
        if not id_aturan:
            raise ValueError("Kode aturan wajib diisi.")
        kondisi = [self._id_kondisi[i] for i in self.list_kondisi.curselection()]
        if not kondisi:
            raise ValueError("Pilih minimal satu faktor IF.")
        if not self.var_then.get():
            raise ValueError("Pilih rekomendasi THEN.")
        return {
            "id": id_aturan,
            "kondisi": kondisi,
            "operator": self.var_operator.get() or "AND",
            "then": self.var_then.get().split(" ", 1)[0],
            "cf_pakar": validasi.parse_cf_pakar(self.var_cf.get()),
            "keterangan": self.var_ket.get().strip(),
            "status_validasi": self.var_status.get() or config.STATUS_BELUM_VALID,
        }

    def tambah_ke(self, basis, data):
        if any(a["id"] == data["id"] for a in basis["aturan"]):
            raise ValueError(f"Kode aturan {data['id']} sudah digunakan.")
        basis["aturan"].append(data)

    def ubah_di(self, basis, data):
        basis["aturan"][_cari(basis["aturan"], data["id"])] = data

    def hapus_dari(self, basis, id_data):
        del basis["aturan"][_cari(basis["aturan"], id_data)]

    def bersihkan(self):
        for var in (self.var_id, self.var_then, self.var_cf, self.var_ket):
            var.set("")
        self.var_operator.set("AND")
        self.var_status.set(config.STATUS_BELUM_VALID)
        self.list_kondisi.selection_clear(0, "end")
        self._bersihkan_pilihan()


class KelolaPengetahuanTab(ttk.Frame):
    """Halaman admin; isi hanya ditampilkan setelah password benar."""

    def __init__(self, master, app):
        super().__init__(master, style="panel.TFrame", padding=config.PAD)
        self.app = app

        self.banner = buat_banner(self, "Kelola Basis Pengetahuan", "")
        self.banner.pack(fill="x")

        # Tampilan terkunci
        self.frame_kunci = ttk.Frame(self, style="panel.TFrame")
        kotak = ttk.Frame(self.frame_kunci, style="panel.TFrame")
        kotak.place(relx=0.5, rely=0.4, anchor="center")
        ttk.Label(kotak, text="Halaman ini terkunci", style="panel.Bold.TLabel").pack()
        ttk.Label(kotak, style="panel.Muted.TLabel",
                  text="Masukkan password admin untuk mengelola faktor, rekomendasi, dan "
                       "aturan CF.").pack(pady=(4, 12))
        ttk.Button(kotak, text="Buka Akses Admin", style="Primary.TButton",
                   command=self.app.minta_akses_admin).pack()

        # Tampilan admin
        self.frame_isi = ttk.Frame(self, style="panel.TFrame")
        self.notebook = ttk.Notebook(self.frame_isi, style="Sub.TNotebook")
        self.notebook.pack(fill="both", expand=True)
        self.panel = [
            (FaktorPanel(self.notebook, app), "Faktor"),
            (RekomendasiPanel(self.notebook, app), "Rekomendasi"),
            (AturanPanel(self.notebook, app), "Aturan CF"),
        ]
        for panel, judul in self.panel:
            self.notebook.add(panel, text=judul)
        self.notebook.select(2)
        tombol = ttk.Frame(self.frame_isi, style="panel.TFrame")
        tombol.place(in_=self.notebook, relx=1.0, y=0, anchor="ne")
        ttk.Button(tombol, text="Ganti Password", style="Kecil.Secondary.TButton",
                   command=self.app.ganti_password_admin).pack(side="left", padx=(0, 6))
        ttk.Button(tombol, text="Kunci Halaman", style="Kecil.Secondary.TButton",
                   command=self.app.kunci_admin).pack(side="left")
        tombol.lift()
        self.perbarui_akses()

    def perbarui_akses(self):
        if self.app.admin_aktif:
            self.frame_kunci.pack_forget()
            self.frame_isi.pack(fill="both", expand=True, pady=(config.PAD, 0))
            self.refresh_semua()
        else:
            self.frame_isi.pack_forget()
            self.frame_kunci.pack(fill="both", expand=True)
            self.banner.sub.configure(text="Mode admin/pakar · dibuka setelah password admin benar")

    def refresh_semua(self):
        self.banner.sub.configure(
            text=f"Mode admin/pakar · versi basis pengetahuan {self.app.basis['versi']} · "
                 "setiap perubahan menaikkan versi, riwayat lama tidak berubah")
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
        self.notebook.pack(fill="both", expand=True, padx=12, pady=(0, 12))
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
        proses = inferensi.jalankan_konsultasi(self.basis, data["jenis_motor"], data["evidence"])
        if proses["status"] != "success":
            messagebox.showerror("Perhitungan CF gagal", proses["pesan"], parent=self)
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
