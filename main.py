"""Entry point Sistem Pakar Rekomendasi Oli Sepeda Motor.

Tugas: memeriksa dependensi, memastikan file data tersedia, membuat
instance App, lalu menjalankan mainloop.

Jalankan dengan: python main.py
"""

import sys

VERSI_PYTHON_MINIMUM = (3, 8)


def periksa_dependensi():
    """Pastikan versi Python dan tkinter tersedia. Mengembalikan daftar masalah."""
    masalah = []
    if sys.version_info < VERSI_PYTHON_MINIMUM:
        masalah.append("Aplikasi membutuhkan Python %d.%d atau lebih baru." % VERSI_PYTHON_MINIMUM)
    try:
        import tkinter  # noqa: F401
        from tkinter import ttk  # noqa: F401
    except ImportError:
        masalah.append("Modul tkinter tidak tersedia. Pasang Python dari python.org "
                       "dengan opsi Tcl/Tk.")
    return masalah


def siapkan_data():
    """Muat basis pengetahuan dan pastikan file riwayat ada.

    Mengembalikan (basis, pesan_error). File yang rusak tidak diubah.
    """
    import data_manager

    try:
        basis = data_manager.load_knowledge_base()
    except data_manager.DataError as e:
        return None, str(e)
    try:
        data_manager.load_riwayat()  # membuat file default bila belum ada
    except data_manager.DataError:
        pass  # ditampilkan oleh tab Riwayat; file rusak tidak ditimpa
    return basis, None


def main():
    masalah = periksa_dependensi()
    if masalah:
        print("Tidak dapat menjalankan aplikasi:\n- " + "\n- ".join(masalah), file=sys.stderr)
        return 1

    import tkinter as tk
    from tkinter import messagebox

    basis, pesan = siapkan_data()
    if basis is None:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Basis Pengetahuan", pesan)
        root.destroy()
        return 1

    from app_tkinter import App

    app = App(basis)
    app.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
