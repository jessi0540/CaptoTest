import tkinter as tk
from tkinter import messagebox

from testtrace.gui import launch

try:
    launch()
except Exception as exc:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "CaptoTest",
        f"CaptoTest no pudo iniciar:\n\n{exc}\n\n"
        "Si el problema continúa, cierra otras ventanas de CaptoTest y usa la versión más reciente.",
    )
    root.destroy()
    raise
