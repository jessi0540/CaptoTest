"""Colores y estilos compartidos por las ventanas de escritorio."""
import sys
import tkinter as tk
from tkinter import ttk


LIGHT = {
    "bg": "#f2f5fa", "card": "#ffffff", "line": "#ced8e6", "ink": "#142b46",
    "muted": "#53677f", "brand": "#235bb8", "brand_dark": "#194887",
    "green": "#17734d", "green_dark": "#105b3c", "amber": "#996000",
    "amber_dark": "#784a00", "navy": "#102642", "navy_light": "#1c3b60",
    "soft": "#e6eefb", "soft_dark": "#d3e2f6", "accent": "#235bb8",
    "field": "#ffffff",
}
DARK = {
    "bg": "#111b2b", "card": "#1b293c", "line": "#42546c", "ink": "#edf3fc",
    "muted": "#b2c2d6", "brand": "#235bb8", "brand_dark": "#194887",
    "green": "#17734d", "green_dark": "#105b3c", "amber": "#996000",
    "amber_dark": "#784a00", "navy": "#0b1524", "navy_light": "#1c3b60",
    "soft": "#283a54", "soft_dark": "#344d6d", "accent": "#a7c7ff",
    "field": "#1b293c",
}
PALETTE = LIGHT.copy()


def system_theme():
    """Usa la preferencia de aplicaciones de Windows; claro en otros sistemas."""
    if sys.platform != "win32":
        return "light"
    import winreg

    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        ) as key:
            light, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
    except FileNotFoundError:
        return "light"
    return "light" if light else "dark"


def resolve_theme(preference):
    if preference not in ("light", "dark", "auto"):
        raise ValueError(f"Tema de interfaz no válido: {preference}")
    return system_theme() if preference == "auto" else preference


def _recolor_widgets(widget, previous, current):
    # Los widgets Tk clásicos no reciben cambios de ttk.Style.
    mapping = {previous[key].lower(): current[key] for key in previous}
    for option in ("background", "foreground", "activebackground", "activeforeground",
                   "highlightbackground", "highlightcolor", "insertbackground"):
        try:
            color = str(widget.cget(option)).lower()
            if color in mapping:
                widget.configure(**{option: mapping[color]})
        except tk.TclError:
            continue
    for child in widget.winfo_children():
        _recolor_widgets(child, previous, current)


def apply_theme(root, preference="light"):
    previous = PALETTE.copy()
    PALETTE.update(DARK if resolve_theme(preference) == "dark" else LIGHT)
    p = PALETTE
    _recolor_widgets(root, previous, p)
    root.configure(background=p["bg"])
    root.option_add("*Toplevel.background", p["bg"])
    root.option_add("*Canvas.background", p["bg"])
    root.option_add("*Text.background", p["field"])
    root.option_add("*Text.foreground", p["ink"])
    root.option_add("*Text.insertBackground", p["ink"])
    root.option_add("*Listbox.background", p["field"])
    root.option_add("*Listbox.foreground", p["ink"])
    root.option_add("*Listbox.selectBackground", p["brand"])
    root.option_add("*Listbox.selectForeground", "#ffffff")
    root.option_add("*Menu.background", p["card"])
    root.option_add("*Menu.foreground", p["ink"])
    root.option_add("*Menu.activeBackground", p["brand"])
    root.option_add("*Menu.activeForeground", "#ffffff")
    root.option_add("*Font", ("Segoe UI", 10))
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=("Segoe UI", 10), background=p["bg"], foreground=p["ink"])
    style.configure("TFrame", background=p["bg"])
    style.configure("TLabel", background=p["bg"], foreground=p["ink"])
    style.configure("Page.TFrame", background=p["bg"])
    style.configure("Card.TFrame", background=p["card"])
    style.configure("Section.TLabel", background=p["card"], foreground=p["accent"], font=("Segoe UI Semibold", 13))
    style.configure("Status.TLabel", background=p["card"], foreground=p["ink"], font=("Segoe UI Semibold", 12))
    style.configure("Finding.TLabel", background=p["card"], font=("Segoe UI Semibold", 12),
                    foreground="#ffca70" if p == DARK else p["amber_dark"])
    for name, background, foreground in (
        ("Waiting", p["soft"], p["accent"]),
        ("Active", p["green"], "#ffffff"),
        ("Paused", p["amber"], "#ffffff"),
    ):
        style.configure(f"{name}.TLabel", background=background, foreground=foreground,
                        padding=(13, 5), font=("Segoe UI Semibold", 10))
    style.configure("Hint.TLabel", background=p["card"], foreground=p["muted"], font=("Segoe UI", 9))
    style.configure("Mic.TLabel", background=p["soft"], foreground=p["ink"], padding=10,
                    font=("Segoe UI Semibold", 10))
    style.configure("Footer.TLabel", background=p["bg"], foreground=p["muted"], font=("Segoe UI", 9))
    style.configure("PanelTitle.TLabel", background=p["bg"], foreground=p["ink"],
                    font=("Segoe UI Semibold", 18))
    style.configure("PanelHeading.TLabel", background=p["bg"], foreground=p["ink"],
                    font=("Segoe UI Semibold", 11))
    style.configure("PanelHint.TLabel", background=p["bg"], foreground=p["muted"], font=("Segoe UI", 9))
    style.configure("PanelPreview.TLabel", background=p["card"], foreground=p["muted"], anchor="center",
                    padding=12)
    for name, base, hover in (("Primary", p["brand"], p["brand_dark"]), ("Success", p["green"], p["green_dark"]),
                              ("Warn", p["amber"], p["amber_dark"]), ("Dark", p["navy"], p["navy_light"])):
        style.configure(f"{name}.TButton", background=base, foreground="#ffffff", borderwidth=0,
                        padding=(14, 10), font=("Segoe UI Semibold", 11))
        style.map(f"{name}.TButton", background=[("disabled", p["soft"]), ("active", hover), ("pressed", hover)],
                  foreground=[("disabled", p["muted"])])
    style.configure("Action.TButton", background=p["soft"], foreground=p["ink"], borderwidth=0,
                    padding=(12, 9), font=("Segoe UI Semibold", 10))
    style.map("Action.TButton", background=[("active", p["soft_dark"])])
    style.configure("Ghost.TButton", background=p["card"], foreground=p["ink"], bordercolor=p["line"],
                    padding=(10, 8), font=("Segoe UI", 10))
    style.map("Ghost.TButton", background=[("active", p["soft"])])
    style.configure("TButton", padding=(12, 7))
    style.map("TButton", background=[("active", p["soft_dark"])], foreground=[("disabled", p["muted"])])
    style.configure("TCheckbutton", background=p["bg"], foreground=p["ink"])
    style.configure("TRadiobutton", background=p["bg"], foreground=p["ink"])
    style.map("TCheckbutton", background=[("active", p["bg"])])
    style.map("TRadiobutton", background=[("active", p["bg"])])
    style.configure("TEntry", fieldbackground=p["field"], foreground=p["ink"], bordercolor=p["line"], padding=6)
    style.configure("TCombobox", fieldbackground=p["field"], foreground=p["ink"], padding=6,
                    background=p["soft"], arrowcolor=p["ink"], bordercolor=p["line"])
    style.map("TCombobox", fieldbackground=[("readonly", p["field"])], foreground=[("readonly", p["ink"])],
              background=[("active", p["soft_dark"])], selectbackground=[("readonly", p["brand"])],
              selectforeground=[("readonly", "#ffffff")])
    style.configure("TNotebook", background=p["bg"], borderwidth=0)
    style.configure("TNotebook.Tab", padding=(16, 8), background=p["soft"], foreground=p["ink"],
                    font=("Segoe UI Semibold", 10))
    style.map("TNotebook.Tab", background=[("selected", p["card"])])
