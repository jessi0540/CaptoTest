import tkinter as tk
from tkinter import messagebox

from testtrace.gui import launch

try:
    launch()
except Exception as exc:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "TestTrace",
        f"TestTrace no pudo iniciar:\n\n{exc}\n\n"
        "Si el problema continúa, cierra otras ventanas de TestTrace y usa la versión más reciente.",
    )
    root.destroy()
    raise
