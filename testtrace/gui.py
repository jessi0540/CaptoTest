"""Interfaz de escritorio de CaptoTest."""
import os
import queue
import subprocess
from datetime import datetime
import time
import tkinter as tk
import uuid
import webbrowser
from pathlib import Path
from tempfile import TemporaryDirectory
from tkinter import filedialog, messagebox, simpledialog, ttk

from .config_translation import decode_config, switch_language
from .reports import export
from .storage import (
    Store, capture_screen, config, default_evidence_dir, default_screenshots_dir,
    resources, save_config, user_dir, validate_config,
)
from .voice import Voice, action_for


PALETTE = {
    "bg": "#eef2f7", "card": "#ffffff", "line": "#d8e1ec", "ink": "#0f2742", "muted": "#52667d",
    "brand": "#1d5fa8", "brand_dark": "#174b82", "green": "#1f9d63", "green_dark": "#17794b",
    "amber": "#d98a0b", "amber_dark": "#b06f06", "navy": "#0f2742", "navy_light": "#1d3b5e",
    "soft": "#e6eef8", "soft_dark": "#d3e2f3",
}


def apply_theme(root):
    """Aplica una apariencia única a la ventana principal y a todos los diálogos."""
    p = PALETTE
    root.configure(background=p["bg"])
    root.option_add("*Toplevel.background", p["bg"])
    root.option_add("*Canvas.background", p["bg"])
    root.option_add("*Font", ("Segoe UI", 10))
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=("Segoe UI", 10), background=p["bg"], foreground=p["ink"])
    style.configure("TFrame", background=p["bg"])
    style.configure("TLabel", background=p["bg"], foreground=p["ink"])
    style.configure("Page.TFrame", background=p["bg"])
    style.configure("Card.TFrame", background=p["card"])
    style.configure("Section.TLabel", background=p["card"], foreground=p["brand"], font=("Segoe UI Semibold", 13))
    style.configure("Status.TLabel", background=p["card"], foreground=p["ink"], font=("Segoe UI Semibold", 12))
    style.configure("Hint.TLabel", background=p["card"], foreground=p["muted"], font=("Segoe UI", 9))
    style.configure("Mic.TLabel", background=p["soft"], foreground=p["brand_dark"], padding=10,
                    font=("Segoe UI Semibold", 10))
    style.configure("Footer.TLabel", background=p["bg"], foreground=p["muted"], font=("Segoe UI", 9))
    for name, base, hover in (("Primary", p["brand"], p["brand_dark"]), ("Success", p["green"], p["green_dark"]),
                              ("Warn", p["amber"], p["amber_dark"]), ("Dark", p["navy"], p["navy_light"])):
        style.configure(f"{name}.TButton", background=base, foreground="#ffffff", borderwidth=0, focusthickness=0,
                        padding=(14, 10), font=("Segoe UI Semibold", 11))
        style.map(f"{name}.TButton", background=[("active", hover), ("pressed", hover)])
    style.configure("Action.TButton", background=p["soft"], foreground=p["brand_dark"], borderwidth=0,
                    padding=(12, 9), font=("Segoe UI Semibold", 10))
    style.map("Action.TButton", background=[("active", p["soft_dark"])])
    style.configure("Ghost.TButton", background=p["card"], foreground=p["ink"], bordercolor=p["line"],
                    padding=(10, 8), font=("Segoe UI", 10))
    style.map("Ghost.TButton", background=[("active", p["soft"])])
    style.configure("TButton", padding=(12, 7))
    style.configure("TEntry", fieldbackground="#ffffff", bordercolor=p["line"], padding=6)
    style.configure("TCombobox", fieldbackground="#ffffff", padding=6)
    style.configure("TNotebook", background=p["bg"], borderwidth=0)
    style.configure("TNotebook.Tab", padding=(16, 8), background=p["soft"], foreground=p["brand_dark"],
                    font=("Segoe UI Semibold", 10))
    style.map("TNotebook.Tab", background=[("selected", p["card"])])


class App:
    def __init__(self, root):
        self.root = root
        self.store = Store()
        self.pending_capture = None
        self.pending_description_close = None
        self.pending_voice_action = None
        self.image_editor = None
        self.mouse_tracker = None
        self.print_screen_hotkey = None
        self.hotkey_events = queue.SimpleQueue()
        self.capture_after_start = False
        self.start_dialog = None
        self.start_name = None
        self.start_type = None
        self.voice = None
        self.icon = None
        self.chip = None
        self.capture_notice = None
        self.capture_audio_count = 0
        self.capture_audio_until = 0.0
        self.suppress_chip = False
        root.title("CaptoTest")
        root.geometry("1000x780")
        root.minsize(780, 620)
        apply_theme(root)
        self.status = tk.StringVar()
        self.pill_text = tk.StringVar(value="● En espera")
        self.mic_status = tk.StringVar(value="Micrófono: listo; el modelo se prepara automáticamente")
        self.mode_hint = tk.StringVar()
        self.voice_summary = tk.StringVar()
        self._build_menu()

        header = tk.Frame(root, background=PALETTE["navy"])
        header.pack(fill="x")
        title_box = tk.Frame(header, background=PALETTE["navy"])
        title_box.pack(side="left", padx=26, pady=18)
        tk.Label(title_box, text="CaptoTest", background=PALETTE["navy"], foreground="#ffffff",
                 font=("Segoe UI Semibold", 26)).pack(anchor="w")
        tk.Label(title_box, text="Pruebas, capturas y documentos  ·  by JEB",
                 background=PALETTE["navy"], foreground="#a9c4e4", font=("Segoe UI", 10)).pack(anchor="w")
        self.pill = tk.Label(header, textvariable=self.pill_text, background=PALETTE["muted"],
                             foreground="#ffffff", font=("Segoe UI Semibold", 11), padx=18, pady=8)
        self.pill.pack(side="right", padx=26)
        tk.Frame(root, background=PALETTE["brand"], height=4).pack(fill="x")

        page = ttk.Frame(root, style="Page.TFrame", padding=(22, 18))
        page.pack(fill="both", expand=True)
        page.columnconfigure(0, weight=3, uniform="cols")
        page.columnconfigure(1, weight=2, uniform="cols")
        page.rowconfigure(1, weight=1)

        status_card = self._card(page, "Estado actual", row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        ttk.Label(status_card, textvariable=self.status, wraplength=900, style="Status.TLabel").pack(anchor="w")

        actions = self._card(page, "Ejecución de pruebas", row=1, column=0, sticky="nsew", padx=(0, 7))
        actions.columnconfigure(0, weight=1, uniform="actions")
        actions.columnconfigure(1, weight=1, uniform="actions")
        for index, (label, callback, button_style) in enumerate((
            ("▶  Iniciar ejecución", self.start, "Primary.TButton"),
            ("📸  Capturar pantalla", self.capture, "Success.TButton"),
            ("⚑  Marcar hallazgo", self.finding, "Warn.TButton"),
            ("■  Finalizar y revisar", self.finish, "Dark.TButton"),
        )):
            ttk.Button(actions, text=label, style=button_style,
                       command=lambda cb=callback: self.safe(cb)).grid(
                           row=index // 2, column=index % 2, sticky="nsew", padx=5, pady=5, ipady=10)
        self.pause_button = ttk.Button(actions, text="⏸  Pausar ejecución", style="Action.TButton",
                                       command=lambda: self.safe(self.pause_resume))
        self.pause_button.grid(row=2, column=0, sticky="nsew", padx=5, pady=5, ipady=6)
        ttk.Button(actions, text="📂  Abrir evidencia", style="Action.TButton",
                   command=lambda: self.safe(self.open_session)).grid(row=2, column=1, sticky="nsew", padx=5,
                                                                       pady=5, ipady=6)
        ttk.Label(actions, textvariable=self.mode_hint, wraplength=520, style="Hint.TLabel").grid(
            row=3, column=0, columnspan=2, sticky="w", padx=5, pady=(8, 0))

        voice_card = self._card(page, "Voz", row=1, column=1, sticky="nsew", padx=(7, 0))
        ttk.Label(voice_card, textvariable=self.mic_status, wraplength=340, style="Mic.TLabel").pack(
            anchor="w", fill="x", pady=(0, 8))
        ttk.Label(voice_card, textvariable=self.voice_summary, wraplength=340, style="Hint.TLabel").pack(
            anchor="w", pady=(0, 10))
        ttk.Button(voice_card, text="🎤  Activar / detener micrófono", style="Action.TButton",
                   command=lambda: self.safe(self.toggle_voice)).pack(fill="x", pady=4, ipady=6)
        ttk.Button(voice_card, text="✎  Editar comandos de voz (alias)", style="Primary.TButton",
                   command=lambda: self.safe(lambda: self.settings("voice"))).pack(fill="x", pady=4, ipady=8)
        ttk.Button(voice_card, text="🧪  Probar micrófono", style="Action.TButton",
                   command=lambda: self.safe(self.first_capture_voice_hint)).pack(fill="x", pady=4, ipady=6)

        utilities = ttk.Frame(page, style="Page.TFrame")
        utilities.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        for label, callback in (
            ("Panel de capturas", self.screenshot_panel), ("Crear documento", self.create_document),
            ("Configuración", self.settings),
            ("Encabezado y pie de reportes", lambda: self.settings("reports")),
            ("Ayuda", self.help), ("Bandeja", self.to_tray),
        ):
            ttk.Button(utilities, text=label, style="Ghost.TButton",
                       command=lambda cb=callback: self.safe(cb)).pack(side="left", expand=True, fill="x", padx=3)
        ttk.Label(page, text="CaptoTest · Por JEB / By JEB", style="Footer.TLabel").grid(
            row=3, column=0, columnspan=2, pady=(12, 0))
        root.bind("<Unmap>", self._on_unmap, add="+")
        root.bind("<Map>", self._on_map, add="+")
        root.protocol("WM_DELETE_WINDOW", self.exit)
        self.update_mode_hint()
        self.refresh()
        root.after(250, self.toggle_voice)
        root.after(300, lambda: self.safe(self.configure_mouse_tracking))
        root.after(300, self.start_print_screen_hotkey)

    def _card(self, parent, title, **grid):
        outer = tk.Frame(parent, background=PALETTE["card"], highlightthickness=1,
                         highlightbackground=PALETTE["line"], highlightcolor=PALETTE["line"])
        outer.grid(**grid)
        tk.Frame(outer, background=PALETTE["brand"], width=5).pack(side="left", fill="y")
        inner = ttk.Frame(outer, style="Card.TFrame", padding=(16, 14))
        inner.pack(side="left", fill="both", expand=True)
        ttk.Label(inner, text=title, style="Section.TLabel").pack(anchor="w", pady=(0, 10))
        body = ttk.Frame(inner, style="Card.TFrame")
        body.pack(fill="both", expand=True)
        return body

    def _build_menu(self):
        menubar = ttk.Frame(self.root, padding=(12, 4))
        menubar.pack(fill="x")
        file_menu = self._menu_button(menubar, "Archivo")
        file_menu.add_command(label="Panel de capturas…", command=lambda: self.safe(self.screenshot_panel))
        file_menu.add_command(label="Modo captura…", command=lambda: self.safe(self.screenshot_mode))
        file_menu.add_command(label="Crear documento…", command=lambda: self.safe(self.create_document))
        file_menu.add_command(label="Probar mi primera captura", command=lambda: self.safe(self.first_capture))
        file_menu.add_command(label="Abrir evidencia…", command=lambda: self.safe(self.open_session))
        file_menu.add_separator()
        file_menu.add_command(label="Salir", command=self.exit)
        voice_menu = self._menu_button(menubar, "Voz")
        voice_menu.add_command(label="Editar comandos de voz (alias)…",
                               command=lambda: self.safe(lambda: self.settings("voice")))
        voice_menu.add_command(label="Activar / detener micrófono", command=lambda: self.safe(self.toggle_voice))
        config_menu = self._menu_button(menubar, "Configuración")
        config_menu.add_command(label="Configuración general…", command=lambda: self.safe(self.settings))
        config_menu.add_command(label="Encabezado y pie de reportes…",
                                command=lambda: self.safe(lambda: self.settings("reports")))
        help_menu = self._menu_button(menubar, "Ayuda")
        help_menu.add_command(label="Ayuda", command=lambda: self.safe(self.help))

    def _menu_button(self, parent, text):
        button = tk.Menubutton(parent, text=text, indicatoron=False, relief="flat",
                               background=PALETTE["bg"], foreground=PALETTE["ink"],
                               activebackground=PALETTE["soft"], activeforeground=PALETTE["brand_dark"],
                               padx=12, pady=6)
        menu = tk.Menu(button, tearoff=False)
        button.configure(menu=menu)
        button.pack(side="left")
        return menu

    def _on_unmap(self, event):
        if event.widget is self.root:
            self.root.after(80, self._show_chip)

    def _on_map(self, event):
        if event.widget is self.root and self.chip and self.chip.winfo_exists():
            self.chip.withdraw()

    def _show_chip(self):
        if self.root.state() != "iconic" or self.suppress_chip:
            return
        if not self.chip or not self.chip.winfo_exists():
            chip = tk.Toplevel(self.root)
            chip.overrideredirect(True)
            chip.attributes("-topmost", True)
            chip.configure(background=PALETTE["navy"])
            tk.Label(chip, textvariable=self.pill_text, background=PALETTE["navy"], foreground="#ffffff",
                     font=("Segoe UI Semibold", 10), padx=12).pack(side="left")
            tk.Button(chip, text="▢ Maximizar CaptoTest", command=self.restore, background=PALETTE["brand"],
                      foreground="#ffffff", relief="flat", font=("Segoe UI Semibold", 10), padx=12,
                      pady=6, cursor="hand2").pack(side="left", padx=6, pady=6)
            self.chip = chip
        self.chip.update_idletasks()
        x = self.root.winfo_screenwidth() - self.chip.winfo_reqwidth() - 24
        y = self.root.winfo_screenheight() - self.chip.winfo_reqheight() - 70
        self.chip.geometry(f"+{x}+{y}")
        self.chip.deiconify()
        self.chip.lift()

    def _without_chip(self, action):
        """Oculta el botón flotante para que no aparezca en la evidencia."""
        self._dismiss_capture_notice()
        chip = self.chip
        visible = bool(chip and chip.winfo_exists() and chip.state() == "normal")
        if visible:
            chip.withdraw()
            self.root.update()
            time.sleep(0.15)
        try:
            return action()
        finally:
            if visible and chip.winfo_exists():
                chip.deiconify()

    def configure_mouse_tracking(self):
        if config().get("highlight_clicks", False):
            if self.mouse_tracker is None:
                from .windows_capture import MouseTracker
                self.mouse_tracker = MouseTracker()
            self.mouse_tracker.start()
        elif self.mouse_tracker:
            self.mouse_tracker.stop()
            self.mouse_tracker = None

    def start_print_screen_hotkey(self):
        from .windows_capture import PrintScreenHotkey

        self.print_screen_hotkey = PrintScreenHotkey(lambda: self.hotkey_events.put(True))
        try:
            self.print_screen_hotkey.start()
        except (OSError, RuntimeError) as exc:
            messagebox.showwarning(
                "Impr Pant", f"No se pudo activar la tecla Impr Pant. Puede estar en uso por otra aplicación. "
                f"Puedes seguir usando los botones.\n\n{exc}", parent=self.root
            )
            return
        self.root.after(100, self.poll_print_screen_hotkey)

    def poll_print_screen_hotkey(self):
        if self.print_screen_hotkey and self.print_screen_hotkey.error:
            messagebox.showerror("Impr Pant", str(self.print_screen_hotkey.error), parent=self.root)
            return
        pressed = False
        while True:
            try:
                self.hotkey_events.get_nowait()
                pressed = True
            except queue.Empty:
                break
        if pressed:
            self.safe(self.on_print_screen)
        self.root.after(100, self.poll_print_screen_hotkey)

    def on_print_screen(self):
        if self.root.grab_current():
            self.mic_status.set("Cierra la ventana actual antes de usar Impr Pant.")
            return
        if self.store.active():
            self.capture()
            return
        self.restore()
        dialog = tk.Toplevel(self.root)
        dialog.title("Impr Pant")
        dialog.transient(self.root)
        dialog.grab_set()
        body = ttk.Frame(dialog, padding=18)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="¿Qué quieres hacer con la captura?").pack(pady=(0, 10))
        ttk.Label(body, text="Una captura independiente no inicia una ejecución. "
                  "Si necesitas una, tendrás que iniciarla manualmente.",
                  wraplength=420).pack(pady=(0, 10))

        def choose(start_run):
            dialog.destroy()
            if start_run:
                self.start(capture_after_start=True)
            else:
                self.screenshot_mode()

        ttk.Button(body, text="Iniciar ejecución y capturar", command=lambda: choose(True)).pack(fill="x", pady=3)
        ttk.Button(body, text="Captura independiente", command=lambda: choose(False)).pack(fill="x", pady=3)
        ttk.Button(body, text="Cancelar", command=dialog.destroy).pack(fill="x", pady=3)

    def grab_screen(self, target, monitor):
        settings = config()
        click_position = None
        if settings.get("highlight_clicks", False):
            tracker = self.mouse_tracker
            if not tracker or not tracker.thread or not tracker.thread.is_alive():
                detail = f": {tracker.error}" if tracker and tracker.error else ""
                raise RuntimeError(f"No está activo el seguimiento de clics{detail}")
            click_position = tracker.position
            if click_position is None:
                self.mic_status.set("Todavía no hay un clic externo que resaltar.")
        capture_screen(target, monitor, include_cursor=settings.get("include_cursor", False),
                       click_position=click_position)

    def _dismiss_capture_notice(self):
        if self.capture_notice and self.capture_notice.winfo_exists():
            self.capture_notice.destroy()
        self.capture_notice = None

    def _capture_saved(self):
        self._dismiss_capture_notice()
        announcement = "Capture saved" if config().get("language", "es") == "en" else "Captura guardada"
        notice = tk.Toplevel(self.root)
        notice.overrideredirect(True)
        notice.attributes("-topmost", True)
        label = tk.Label(notice, text=f"✓  {announcement}", bg=PALETTE["green"], fg="white",
                         font=("Segoe UI Semibold", 14), padx=24, pady=14)
        label.pack()
        notice.update_idletasks()
        x = max(0, (notice.winfo_screenwidth() - notice.winfo_reqwidth()) // 2)
        notice.geometry(f"+{x}+30")
        self.capture_notice = notice

        def animate(step):
            if not notice.winfo_exists():
                return
            label.configure(bg=PALETTE["green"] if step % 2 == 0 else PALETTE["green_dark"])
            if step < 3:
                notice.after(200, animate, step + 1)
            else:
                notice.after(900, notice.destroy)

        animate(0)
        try:
            process = subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                 "$ErrorActionPreference = 'Stop'; $voice = New-Object -ComObject SAPI.SpVoice; "
                 f"[void]$voice.Speak('{announcement}')"],
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except OSError as exc:
            self.mic_status.set(f"No se pudo reproducir el aviso de voz: {exc}")
            return

        self.capture_audio_count += 1

        def check_audio():
            if process.poll() is None:
                self.root.after(200, check_audio)
            else:
                _, error = process.communicate()
                self.capture_audio_count -= 1
                self.capture_audio_until = time.monotonic() + 1
                if process.returncode:
                    detail = error.decode("utf-8", errors="replace").strip()
                    self.mic_status.set(f"No se pudo reproducir el aviso de voz: {detail}")

        self.root.after(200, check_audio)

    def first_capture_voice_hint(self):
        if not self.voice:
            self.toggle_voice()
        messagebox.showinfo(
            "Probar micrófono",
            "Di una frase, por ejemplo «captura». Lo que escuche CaptoTest aparecerá en la tarjeta Voz.",
            parent=self.root)

    def safe(self, callback):
        try:
            callback()
        except (ValueError, OSError, RuntimeError) as exc:
            messagebox.showerror("CaptoTest", str(exc), parent=self.root)

    def refresh(self):
        try:
            session = self.store.active()
            if session:
                state = "Pausada" if session.get("paused") else "Activa"
                self.status.set(f"Ejecución {state.lower()}: {session['name']} ({len(session['captures'])} capturas)")
                self.pause_button.configure(text="▶  Reanudar ejecución" if session.get("paused")
                                            else "⏸  Pausar ejecución")
                self.pill_text.set(f"● {state} · {len(session['captures'])} capturas")
                self.pill.configure(background=PALETTE["amber"] if session.get("paused") else PALETTE["green"])
            else:
                self.status.set(f"En espera; di «{self.start_phrase}» o pulsa Iniciar ejecución.")
                self.pause_button.configure(text="⏸  Pausar ejecución")
                self.pill_text.set("● En espera")
                self.pill.configure(background=PALETTE["muted"])
        except (ValueError, OSError) as exc:
            self.status.set(f"Error al leer la sesión: {exc}")
        self.root.after(1500, self.refresh)

    def update_mode_hint(self):
        value = config()
        aliases = value["aliases"]
        self.start_phrase = aliases["start"][0]
        voice_flow = (
            f"Por voz: «{self.start_phrase}» → «{aliases['case'][0]}» o «{aliases['defect'][0]}» → "
            f"di el nombre → «{aliases['save_name'][0]}». También puedes «{aliases['pause'][0]}», "
            f"«{aliases['resume'][0]}» y «{aliases['finish'][0]}»."
        )
        if value.get("mode", "guided") == "meeting":
            self.mode_hint.set(
                "Modo reunión: Capturar y Marcar hallazgo no abren diálogos. "
                "Agrega o edita las descripciones al finalizar, en la revisión. " + voice_flow
            )
        else:
            self.mode_hint.set(
                "Modo guiado: después de cada captura puedes dictar la descripción; "
                f"di «{aliases['save_description'][0]}» o «{aliases['skip_description'][0]}» "
                "para cerrar el cuadro. " + voice_flow
            )

        self.voice_summary.set(
            f"Comandos activos: «{aliases['start'][0]}», «{aliases['capture'][0]}», «{aliases['pause'][0]}», "
            f"«{aliases['resume'][0]}», «{aliases['finish'][0]}». Cámbialos con el botón azul."
        )

    def screenshot_panel(self):
        """Muestra las capturas independientes de las ejecuciones."""
        from PIL import Image, ImageTk

        folder = Path(config().get("screenshots_dir") or default_screenshots_dir()).expanduser()
        folder.mkdir(parents=True, exist_ok=True)
        window = tk.Toplevel(self.root)
        window.title("Panel de capturas")
        window.geometry("850x600")
        ttk.Label(window, text=f"Carpeta: {folder}", wraplength=800).pack(anchor="w", padx=12, pady=8)
        ttk.Label(window, text="Selecciona capturas con Ctrl o Mayús para crear un documento o compararlas.").pack(
            anchor="w", padx=12)
        content = ttk.Frame(window, padding=10)
        listing = tk.Listbox(content, exportselection=False, selectmode="extended", width=35)
        listing.pack(side="left", fill="y")
        preview = ttk.Label(content, text="Selecciona una captura")
        preview.pack(side="left", fill="both", expand=True, padx=10)
        refresh_status = tk.StringVar()
        ttk.Label(window, textvariable=refresh_status).pack(anchor="w", padx=12)
        files = []

        def refresh():
            if not window.winfo_exists():
                return
            selected = {files[index] for index in listing.curselection()}
            files[:] = sorted(folder.glob("*.png"), key=lambda item: item.stat().st_mtime, reverse=True)
            listing.delete(0, "end")
            for index, path in enumerate(files):
                listing.insert("end", path.name)
                if path in selected:
                    listing.selection_set(index)
            if listing.curselection():
                show()
            else:
                preview.configure(image="", text="Selecciona una captura")
                preview.image = None
            refresh_status.set(f"Actualizado: {len(files)} captura(s) en la carpeta.")

        def show(_event=None):
            selection = listing.curselection()
            if not selection:
                return
            try:
                with Image.open(files[selection[0]]) as image:
                    image.thumbnail((520, 400))
                    photo = ImageTk.PhotoImage(image.copy(), master=window)
                preview.configure(image=photo, text="")
                preview.image = photo
            except (OSError, ValueError) as exc:
                messagebox.showerror("Panel de capturas", str(exc), parent=window)

        def take_capture():
            window.withdraw()
            try:
                self.screenshot_mode(on_saved=refresh)
            finally:
                window.deiconify()
                window.lift()
                refresh()

        def open_selected():
            selection = listing.curselection()
            if selection:
                os.startfile(str(files[selection[0]]))

        def edit_selected():
            selection = listing.curselection()
            if len(selection) != 1:
                raise ValueError("Selecciona una sola captura para editarla.")
            source_path = files[selection[0]]
            with Image.open(source_path) as source:
                image = source.copy()

            def save_edit(edited):
                target = filedialog.asksaveasfilename(
                    parent=self.image_editor.window, title="Guardar copia editada", defaultextension=".png",
                    initialdir=str(folder), initialfile=f"{source_path.stem}_editada.png",
                    filetypes=[("Imagen PNG", "*.png")],
                )
                if not target:
                    return False
                target_path = Path(target)
                try:
                    stream = target_path.open("xb")
                except FileExistsError as exc:
                    raise ValueError("Elige un nombre nuevo para conservar las imágenes existentes.") from exc
                try:
                    with stream:
                        edited.save(stream, format="PNG")
                except (OSError, ValueError):
                    target_path.unlink(missing_ok=True)
                    raise
                refresh()

            self.open_image_editor(window, image, save_edit)

        def create_selected_document():
            selected = [files[index] for index in listing.curselection()]
            if not selected:
                raise ValueError("Selecciona al menos una captura para crear un documento.")
            dialog = tk.Toplevel(window)
            dialog.title("Documento de capturas")
            dialog.transient(window)
            dialog.grab_set()
            body = ttk.Frame(dialog, padding=16)
            body.pack(fill="both", expand=True)
            ttk.Label(body, text=f"Capturas seleccionadas: {len(selected)}").pack(anchor="w")
            ttk.Label(body, text="Nombre:").pack(anchor="w", pady=(10, 0))
            name = ttk.Entry(body, width=55)
            name.pack(fill="x")
            name.focus_set()
            kinds = {"Caso de prueba": "case", "Defecto": "defect", "Documento general": "document"}
            ttk.Label(body, text="Tipo:").pack(anchor="w", pady=(10, 0))
            kind = ttk.Combobox(body, values=tuple(kinds), state="readonly")
            kind.set("Documento general")
            kind.pack(fill="x")
            formats = {"Word, PDF y HTML": "all", "Solo Word": "docx", "Solo PDF": "pdf",
                       "Solo HTML": "html"}
            ttk.Label(body, text="Formato:").pack(anchor="w", pady=(10, 0))
            format_ = ttk.Combobox(body, values=tuple(formats), state="readonly")
            format_.set("Word, PDF y HTML")
            format_.pack(fill="x")

            def create():
                chosen_format = formats[format_.get()]
                try:
                    result_folder, session = self.store.create_from_images(
                        kinds[kind.get()], name.get(), config(), selected
                    )
                except (ValueError, OSError, RuntimeError) as exc:
                    messagebox.showerror("Documento de capturas", str(exc), parent=dialog)
                    return
                dialog.destroy()
                try:
                    reports = export(result_folder, session, chosen_format)
                except (ValueError, OSError, RuntimeError) as exc:
                    messagebox.showerror("Documento de capturas",
                                         f"Las capturas se conservaron en {result_folder}, pero no se pudo "
                                         f"crear el reporte: {exc}", parent=window)
                    return
                self.show_export_result(window, result_folder, reports)

            ttk.Button(body, text="Crear documento", command=create).pack(pady=(14, 0))

        def compare_selected():
            from .image_comparison import compare_images

            selection = listing.curselection()
            if len(selection) != 2:
                raise ValueError("Selecciona exactamente dos capturas para compararlas.")
            first, second = (files[index] for index in selection)
            comparison, changed, total = compare_images(first, second)
            result = tk.Toplevel(window)
            result.title("Comparación de capturas")
            ttk.Label(result, text=f"{first.name} → {second.name}", wraplength=800).pack(padx=10, pady=5)
            ttk.Label(result, text=f"Píxeles distintos: {changed:,} de {total:,} ({changed / total:.2%})").pack()
            scaled = comparison.copy()
            scaled.thumbnail((int(result.winfo_screenwidth() * 0.8), int(result.winfo_screenheight() * 0.7)))
            photo = ImageTk.PhotoImage(scaled, master=result)
            image_label = ttk.Label(result, image=photo)
            image_label.image = photo
            image_label.pack(padx=10, pady=10)

            def save_comparison():
                target = filedialog.asksaveasfilename(
                    parent=result, title="Guardar comparación", defaultextension=".png",
                    initialdir=str(folder), initialfile="Comparacion.png", filetypes=[("Imagen PNG", "*.png")],
                )
                if not target:
                    return
                if Path(target).resolve() in (first.resolve(), second.resolve()):
                    raise ValueError("Guarda la comparación en otro archivo para conservar los originales.")
                comparison.save(target, format="PNG")
                refresh()

            ttk.Button(result, text="Guardar comparación…",
                       command=lambda: self.safe(save_comparison)).pack(pady=(0, 10))

        listing.bind("<<ListboxSelect>>", show)
        actions = ttk.Frame(window, padding=10)
        actions.pack(side="bottom", fill="x")
        ttk.Button(actions, text="Nueva captura", command=lambda: self.safe(take_capture)).grid(row=0, column=0, padx=4, pady=4)
        ttk.Button(actions, text="Abrir imagen", command=lambda: self.safe(open_selected)).grid(row=0, column=1, padx=4, pady=4)
        ttk.Button(actions, text="Comparar dos capturas", command=lambda: self.safe(compare_selected)).grid(
            row=0, column=2, padx=4, pady=4)
        ttk.Button(actions, text="Crear documento", command=lambda: self.safe(create_selected_document)).grid(
            row=1, column=0, padx=4, pady=4)
        ttk.Button(actions, text="Abrir carpeta", command=lambda: self.safe(
            lambda: os.startfile(str(folder)))).grid(row=1, column=1, padx=4, pady=4)
        ttk.Button(actions, text="Actualizar", command=lambda: self.safe(refresh)).grid(
            row=1, column=2, padx=4, pady=4)
        ttk.Button(actions, text="Editar captura", command=lambda: self.safe(edit_selected)).grid(
            row=2, column=0, padx=4, pady=4)
        content.pack(fill="both", expand=True)
        refresh()

    def show_export_result(self, parent, folder, reports):
        dialog = tk.Toplevel(parent)
        dialog.title("Documento creado")
        dialog.transient(parent)
        body = ttk.Frame(dialog, padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=f"Guardado en:\n{folder}", wraplength=600).pack(anchor="w", pady=(0, 10))
        for path in reports:
            ttk.Button(body, text=f"Abrir {path.suffix.lstrip('.').upper()}",
                       command=lambda p=path: self.safe(lambda: os.startfile(str(p)))).pack(fill="x", pady=2)
        ttk.Button(body, text="Abrir carpeta",
                   command=lambda: self.safe(lambda: os.startfile(str(folder)))).pack(fill="x", pady=2)
        ttk.Button(body, text="Cerrar", command=dialog.destroy).pack(fill="x", pady=(8, 0))

    def screenshot_mode(self, on_saved=None):
        """Captura un monitor para previsualizarlo antes de guardar el PNG."""
        from PIL import Image, ImageTk

        monitor = config()["monitor"]
        previous_suppression = self.suppress_chip
        self.suppress_chip = True
        self.root.withdraw()
        try:
            self.root.update()
            time.sleep(0.25)
            with TemporaryDirectory() as temp_dir:
                path = Path(temp_dir) / "captura.png"
                self._without_chip(lambda: self.grab_screen(path, monitor))
                with Image.open(path) as source:
                    screenshot = source.copy()
        finally:
            self.suppress_chip = previous_suppression
            self.root.deiconify()

        preview = tk.Toplevel(self.root)
        preview.title("Vista previa de captura")
        preview.transient(self.root)
        preview.grab_set()
        image_label = ttk.Label(preview)
        image_label.pack(padx=12, pady=(12, 0))
        size = ttk.Label(preview)
        size.pack(pady=6)

        def update_preview():
            scaled = screenshot.copy()
            scaled.thumbnail((int(preview.winfo_screenwidth() * 0.85),
                              int(preview.winfo_screenheight() * 0.70)))
            photo = ImageTk.PhotoImage(scaled, master=preview)
            image_label.configure(image=photo)
            image_label.image = photo
            size.configure(text=f"{screenshot.width} × {screenshot.height} px")

        def edit():
            def save_edit(edited):
                nonlocal screenshot
                screenshot = edited
                update_preview()

            self.open_image_editor(preview, screenshot, save_edit)

        update_preview()

        def save():
            folder = Path(config().get("screenshots_dir") or default_screenshots_dir()).expanduser()
            folder.mkdir(parents=True, exist_ok=True)
            target = filedialog.asksaveasfilename(
                parent=preview, title="Guardar captura", defaultextension=".png",
                initialdir=str(folder),
                initialfile=datetime.now().strftime("Captura_%Y%m%d_%H%M%S.png"),
                filetypes=[("Imagen PNG", "*.png")],
            )
            if target:
                screenshot.save(target, format="PNG")
                preview.destroy()
                self._capture_saved()
                if on_saved:
                    on_saved()

        buttons = ttk.Frame(preview, padding=(12, 0, 12, 12))
        buttons.pack()
        ttk.Button(buttons, text="Guardar PNG", style="Primary.TButton",
                   command=lambda: self.safe(save)).pack(side="left", padx=4)
        manual_button = ttk.Button(buttons, text="Editar manual", command=lambda: self.safe(edit))
        manual_button.pack(side="left", padx=4)
        self._tooltip(manual_button, "Elige las herramientas y marca las zonas con el ratón.")
        ttk.Button(buttons, text="Descartar", command=preview.destroy).pack(side="left", padx=4)

    def open_image_editor(self, parent, image, on_save):
        from .image_editor import ImageEditor

        if self.image_editor and self.image_editor.window.winfo_exists():
            self.image_editor.window.lift()
            return
        self.image_editor = ImageEditor(parent, image, on_save,
                                        lambda: setattr(self, "image_editor", None),
                                        language=config().get("language", "es"))

    def edit_session_capture(self, item):
        from PIL import Image

        folder, _ = self.store.get()
        with Image.open(folder / item["file"]) as source:
            image = source.copy()
        self.open_image_editor(self.root, image,
                               lambda edited: self.store.edit_capture(item["id"], edited))
        if self.image_editor:
            self.root.wait_window(self.image_editor.window)

    def create_document(self):
        self.screenshot_panel()

    def first_capture(self):
        settings = config()
        monitor = simpledialog.askinteger(
            "Captura de prueba", "Número del monitor (empieza en 1):",
            initialvalue=settings["monitor"], minvalue=1, parent=self.root,
        )
        if monitor is None:
            return
        folder = Path(settings.get("evidence_dir") or default_evidence_dir()).expanduser()
        folder /= "Capturas de prueba"
        folder.mkdir(parents=True, exist_ok=True)
        stem = datetime.now().strftime("Captura_%Y%m%d_%H%M%S")
        path = folder / f"{stem}.png"
        number = 2
        while path.exists():
            path = folder / f"{stem}_{number}.png"
            number += 1
        self.suppress_chip = True
        self.root.iconify()
        self.root.update()
        try:
            self._dismiss_capture_notice()
            self.grab_screen(path, monitor)
        finally:
            self.suppress_chip = False
            self.root.deiconify()
        settings["monitor"] = monitor
        save_config(settings)
        self._capture_saved()
        messagebox.showinfo("Captura de prueba", f"Guardada en:\n{path}", parent=self.root)

    def start(self, capture_after_start=False):
        if self.store.active():
            raise ValueError("Ya hay una ejecución activa. Finalízala antes de iniciar otra.")
        if self.start_dialog and self.start_dialog.winfo_exists():
            self.start_dialog.lift()
            return
        dialog = tk.Toplevel(self.root)
        self.capture_after_start = capture_after_start
        dialog.title("Nueva ejecución")
        dialog.geometry("700x460")
        dialog.protocol("WM_DELETE_WINDOW", lambda: self._close_start_dialog(dialog))
        self.start_dialog = dialog
        self.start_type = tk.StringVar(value="case")
        self.start_name = tk.StringVar()
        aliases = config()["aliases"]
        body = ttk.Frame(dialog, padding=20)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="Nueva ejecución", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(body, text=f"Elige el tipo. Puedes decir «{aliases['case'][0]}» o «{aliases['defect'][0]}».",
                  wraplength=560).pack(anchor="w", pady=(8, 12))
        ttk.Radiobutton(body, text="Caso de prueba", value="case", variable=self.start_type).pack(anchor="w")
        ttk.Radiobutton(body, text="Defecto", value="defect", variable=self.start_type).pack(anchor="w")
        ttk.Radiobutton(body, text="Documento general", value="document", variable=self.start_type).pack(anchor="w")
        ttk.Label(body, text=f"Nombre (puedes dictarlo y decir «{aliases['save_name'][0]}»):").pack(
            anchor="w", pady=(14, 4))
        entry = ttk.Entry(body, textvariable=self.start_name, width=68)
        entry.pack(fill="x")
        entry.focus_set()
        buttons = ttk.Frame(body)
        buttons.pack(fill="x", pady=(18, 0))
        ttk.Button(buttons, text="Iniciar ejecución", command=self._save_start_dialog).pack(side="right")
        ttk.Button(buttons, text="Cancelar", command=lambda: self._close_start_dialog(dialog)).pack(
            side="right", padx=8
        )
        dialog.grab_set()

    def _close_start_dialog(self, dialog):
        if dialog.winfo_exists():
            dialog.destroy()
        if self.start_dialog is dialog:
            self.start_dialog = None
            self.start_name = None
            self.start_type = None
            self.capture_after_start = False

    def _save_start_dialog(self):
        if not self.start_dialog or not self.start_name or not self.start_type:
            return
        name = self.start_name.get().strip()
        if not name:
            messagebox.showerror("Nueva ejecución", "Dicta o escribe el nombre antes de iniciar.",
                                 parent=self.start_dialog)
            return
        try:
            self.store.start(self.start_type.get(), name, config())
        except (ValueError, OSError, RuntimeError) as exc:
            messagebox.showerror("Nueva ejecución", str(exc), parent=self.start_dialog)
            return
        dialog = self.start_dialog
        capture_after_start = self.capture_after_start
        self._close_start_dialog(dialog)
        self.status.set(f"Ejecución activa: {name} (0 capturas)")
        if capture_after_start:
            self.root.iconify()
            self.root.after(350, lambda: self.safe(self.capture))

    def capture(self, event_id=None):
        session = self.store.active()
        if not session:
            raise ValueError("No hay una ejecución activa.")
        item = self._without_chip(lambda: self.store.capture(event_id=event_id, grabber=self.grab_screen))
        self._capture_saved()
        edit_mode = session["profile"].get("capture_edit_mode", "none")
        if edit_mode != "none":
            self.edit_session_capture(item)
        if session["profile"]["mode"] == "guided" and session["profile"].get("capture_descriptions", True):
            self.describe(item["id"])

    def describe(self, capture_id):
        dialog = tk.Toplevel(self.root)
        dialog.title("Descripción de la captura")
        dialog.geometry("700x300")
        aliases = config()["aliases"]
        ttk.Label(dialog, text=(f"Dicta o escribe la descripción. Para terminar, di "
                                f"«{aliases['save_description'][0]}» o «{aliases['skip_description'][0]}»."),
                  wraplength=600).pack(padx=10, pady=10)
        note = tk.StringVar()
        self.pending_capture = note
        entry = ttk.Entry(dialog, textvariable=note, width=65)
        entry.pack(padx=10)
        entry.focus_set()

        def close(save):
            if save:
                try:
                    self.store.describe(capture_id, note.get())
                except (ValueError, OSError) as exc:
                    self.pending_voice_action = None
                    messagebox.showerror("Descripción", str(exc), parent=dialog)
                    return
            self.pending_capture = None
            self.pending_description_close = None
            dialog.destroy()

        self.pending_description_close = close

        def disable_descriptions(future):
            try:
                self.store.set_capture_descriptions(False)
                if future:
                    value = config()
                    value["capture_descriptions"] = False
                    save_config(value)
            except (ValueError, OSError) as exc:
                messagebox.showerror("Descripción", str(exc), parent=dialog)
                return
            close(True)

        ttk.Button(dialog, text="Guardar descripción", command=lambda: close(True)).pack(pady=5)
        ttk.Button(dialog, text="Omitir", command=lambda: close(False)).pack()
        ttk.Button(dialog, text="No pedir más en esta ejecución",
                   command=lambda: disable_descriptions(False)).pack(pady=5)
        ttk.Button(dialog, text="No pedir más, tampoco en futuras ejecuciones",
                   command=lambda: disable_descriptions(True)).pack()
        dialog.protocol("WM_DELETE_WINDOW", lambda: close(False))
        dialog.grab_set()
        self.root.wait_window(dialog)
        pending_action = self.pending_voice_action
        self.pending_voice_action = None
        if pending_action == "finish":
            self.finish()
        elif pending_action == "pause":
            self.pause_resume(force_pause=True)
        elif pending_action == "resume":
            self.pause_resume(force_pause=False)

    def finding(self, event_id=None):
        session = self.store.active()
        if not session:
            raise ValueError("No hay una ejecución activa.")
        item = self._without_chip(
            lambda: self.store.capture(finding=True, event_id=event_id, grabber=self.grab_screen)
        )
        self._capture_saved()
        edit_mode = session["profile"].get("capture_edit_mode", "none")
        if edit_mode != "none":
            self.edit_session_capture(item)
        if session["profile"]["mode"] == "guided" and session["profile"].get("capture_descriptions", True):
            self.describe(item["id"])

    def pause_resume(self, force_pause=None):
        session = self.store.active()
        if not session:
            raise ValueError("No hay una ejecución activa que pausar o reanudar.")
        if force_pause is True or (force_pause is None and not session.get("paused")):
            self.store.pause()
            self.status.set(f"Ejecución pausada: {session['name']}")
        else:
            self.store.resume()
            self.status.set(f"Ejecución reanudada: {session['name']}")

    def finish(self):
        folder, session = self.store.get()
        review = tk.Toplevel(self.root)
        review.title("Revisión de la ejecución")
        review.geometry(f"{min(980, review.winfo_screenwidth() - 80)}x"
                        f"{min(700, review.winfo_screenheight() - 100)}")
        review.minsize(min(760, review.winfo_screenwidth() - 80),
                       min(520, review.winfo_screenheight() - 100))
        ttk.Label(review, text=f"{session['name']} — {len(session['captures'])} capturas").pack()
        entries = []
        content_area = ttk.Frame(review)
        canvas = tk.Canvas(content_area)
        scrollbar = ttk.Scrollbar(content_area, orient="vertical", command=canvas.yview)
        content = ttk.Frame(canvas)
        content.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=content, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)
        for number, item in enumerate(session["captures"], 1):
            ttk.Label(content, text=f"{number}. {item['time']}").pack(anchor="w")
            value = tk.StringVar(value=item["description"])
            ttk.Entry(content, textvariable=value, width=80).pack()
            entries.append((item["id"], value))
        result = ttk.Combobox(review, values=["Pasado", "Fallado", "Bloqueado", "No ejecutado", "Abierto"], state="normal")
        if session["type"] == "document":
            result.set("No aplica")
        else:
            ttk.Label(review, text="Resultado o estado:").pack()
            result.pack()

        def complete(report):
            try:
                if not result.get().strip():
                    raise ValueError("Selecciona un resultado o estado.")
                for capture_id, value in entries:
                    self.store.describe(capture_id, value.get())
                out_folder, out_session = self.store.finish(result.get())
                review.destroy()
                if report:
                    export(out_folder, out_session, report)
                messagebox.showinfo("Ejecución finalizada", f"Guardada en:\n{out_folder}", parent=self.root)
            except (ValueError, OSError, RuntimeError) as exc:
                messagebox.showerror("CaptoTest", str(exc), parent=review if review.winfo_exists() else self.root)

        def create_defect():
            if not session["findings"]:
                messagebox.showerror("Defecto", "Esta ejecución no tiene hallazgos.", parent=review)
                return
            dialog = tk.Toplevel(review)
            dialog.title("Crear defecto")
            dialog.transient(review)
            dialog.geometry(f"{min(780, dialog.winfo_screenwidth() - 80)}x"
                            f"{min(680, dialog.winfo_screenheight() - 80)}")
            dialog.grab_set()
            body = ttk.Frame(dialog, padding=16)
            body.pack(fill="both", expand=True)
            body.columnconfigure(1, weight=1)
            body.rowconfigure(3, weight=1)
            body.rowconfigure(4, weight=1)
            ttk.Label(body, text="Hallazgo:").grid(row=0, column=0, sticky="w", pady=4)
            finding_choice = ttk.Combobox(body, state="readonly",
                                          values=[f"Hallazgo {i}" for i in range(1, len(session["findings"]) + 1)])
            finding_choice.current(0)
            finding_choice.grid(row=0, column=1, sticky="ew", pady=4)
            ttk.Label(body, text="Capturas (números separados por coma):").grid(row=1, column=0, sticky="w", pady=4)
            selection = ttk.Entry(body)
            selection.grid(row=1, column=1, sticky="ew", pady=4)

            def suggest(_event=None):
                finding = session["findings"][finding_choice.current()]
                suggested = [c["id"] for c in session["captures"]
                             if c["id"] in (finding["previous_capture_id"], finding["capture_id"])]
                numbers = [str(i + 1) for i, c in enumerate(session["captures"]) if c["id"] in suggested]
                selection.delete(0, "end")
                selection.insert(0, ",".join(numbers))

            finding_choice.bind("<<ComboboxSelected>>", suggest)
            suggest()
            ttk.Label(body, text="Título:").grid(row=2, column=0, sticky="w", pady=4)
            title = ttk.Entry(body)
            title.grid(row=2, column=1, sticky="ew", pady=4)
            ttk.Label(body, text="Resultado esperado:").grid(row=3, column=0, sticky="nw", pady=4)
            expected = tk.Text(body, height=4, wrap="word")
            expected.grid(row=3, column=1, sticky="nsew", pady=4)
            ttk.Label(body, text="Resultado real:").grid(row=4, column=0, sticky="nw", pady=4)
            actual = tk.Text(body, height=4, wrap="word")
            actual.grid(row=4, column=1, sticky="nsew", pady=4)
            levels = ("Baja", "Media", "Alta", "Crítica")
            ttk.Label(body, text="Severidad:").grid(row=5, column=0, sticky="w", pady=4)
            severity = ttk.Combobox(body, values=levels, state="readonly")
            severity.current(1)
            severity.grid(row=5, column=1, sticky="ew", pady=4)
            ttk.Label(body, text="Criticidad:").grid(row=6, column=0, sticky="w", pady=4)
            criticality = ttk.Combobox(body, values=levels, state="readonly")
            criticality.current(1)
            criticality.grid(row=6, column=1, sticky="ew", pady=4)
            ttk.Label(body, text="Prioridad:").grid(row=7, column=0, sticky="w", pady=4)
            priority = ttk.Entry(body)
            priority.grid(row=7, column=1, sticky="ew", pady=4)

            def save_defect():
                try:
                    indexes = [int(n.strip()) for n in selection.get().split(",")]
                    if any(n < 1 or n > len(session["captures"]) for n in indexes):
                        raise ValueError("Número de captura no válido.")
                    finding = session["findings"][finding_choice.current()]
                    self.store.create_defect(
                        finding["id"], [session["captures"][n - 1]["id"] for n in indexes],
                        title.get(), expected.get("1.0", "end-1c"), actual.get("1.0", "end-1c"),
                        severity.get(), priority.get(), criticality.get(),
                    )
                except (ValueError, OSError) as exc:
                    messagebox.showerror("Defecto", str(exc), parent=dialog)
                    return
                dialog.destroy()
                messagebox.showinfo("Defecto", "Defecto guardado.", parent=review)

            buttons = ttk.Frame(body)
            buttons.grid(row=8, column=0, columnspan=2, sticky="e", pady=(12, 0))
            ttk.Button(buttons, text="Cancelar", command=dialog.destroy).pack(side="left", padx=4)
            ttk.Button(buttons, text="Guardar defecto", command=save_defect).pack(side="left", padx=4)
            title.focus_set()

        buttons = ttk.Frame(review)
        buttons.pack(side="bottom", fill="x")
        for column in range(2):
            buttons.columnconfigure(column, weight=1)
        for index, (text, command) in enumerate((
            ("Crear defecto de hallazgo", create_defect),
            ("Crear Word, PDF y visor HTML", lambda: complete("all")),
            ("Solo reporte HTML", lambda: complete("html")),
            ("Conservar solo capturas y notas", lambda: complete(False)),
            ("Volver a la ejecución", review.destroy),
        )):
            ttk.Button(buttons, text=text, command=command).grid(
                row=index // 2, column=index % 2, sticky="ew", padx=5, pady=4)
        content_area.pack(side="top", fill="both", expand=True)

    def open_session(self):
        folder = Path(config().get("evidence_dir") or default_evidence_dir()).expanduser()
        path = filedialog.askopenfilename(title="Abrir evidencia", initialdir=str(folder),
                                          filetypes=[("Manifiesto", "session.json")])
        if not path:
            return
        from .storage import read_json
        folder = Path(path).parent
        session = read_json(Path(path))
        if messagebox.askyesno("Evidencia", f"{session['name']}\n¿Crear Word, PDF y visor HTML?", parent=self.root):
            export(folder, session, "all")
            messagebox.showinfo("Evidencia", f"Reportes guardados en:\n{folder}", parent=self.root)

    def settings(self, selected_tab=None):
        value = config()
        window = tk.Toplevel(self.root)
        window.title("Configuración")
        window.geometry("800x680")
        notebook = ttk.Notebook(window)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)
        entries = {}

        def add_tab(title, fields):
            tab = ttk.Frame(notebook, padding=12)
            notebook.add(tab, text=title)
            for key, label, tip in fields:
                row = ttk.Frame(tab)
                row.pack(fill="x", pady=4)
                ttk.Label(row, text=label, width=24).pack(side="left")
                entry = ttk.Entry(row, width=58)
                entry.insert(0, str(value.get(key, "")))
                entry.pack(side="left", fill="x", expand=True)
                self._tooltip(entry, tip)
                entries[key] = entry
            return tab

        profile_tab = add_tab("Perfil", (
            ("project", "Proyecto", "Nombre del proyecto que aparecerá en los reportes."),
            ("system", "Sistema", "Sistema o producto bajo prueba."),
            ("module", "Módulo", "Módulo bajo prueba."),
            ("environment", "Ambiente", "Ambiente de ejecución, por ejemplo QA o staging."),
            ("build", "Build", "Versión o build bajo prueba."),
            ("executor", "Ejecutor", "Persona que realiza la prueba."),
            ("role", "Rol", "Rol del ejecutor."),
        ))
        language_row = ttk.Frame(profile_tab)
        language_row.pack(fill="x", pady=4)
        ttk.Label(language_row, text="Idioma / Language", width=24).pack(side="left")
        languages = {"Español": "es", "English": "en"}
        language = ttk.Combobox(language_row, values=tuple(languages), state="readonly")
        language.set("English" if value.get("language", "es") == "en" else "Español")
        language.pack(side="left", fill="x", expand=True)
        evidence_tab = add_tab("Evidencias", (
            ("monitor", "Monitor", "Número del monitor que se capturará (empieza en 1)."),
            ("mode", "Modo", "guided solicita descripción tras capturar; meeting no interrumpe."),
            ("evidence_dir", "Carpeta de evidencia", "Vacío usa la carpeta de evidencias predeterminada."),
            ("screenshots_dir", "Carpeta de capturas", "Vacío usa la carpeta de capturas predeterminada."),
            ("folder_pattern", "Formato de carpeta", "Tokens: {name}, {date}, {time} y {number}."),
        ))
        path_row = ttk.Frame(evidence_tab)
        path_row.pack(fill="x", pady=(4, 0))
        ttk.Label(path_row, text=" ", width=24).pack(side="left")
        ttk.Button(path_row, text="Elegir carpeta…", command=lambda: self._choose_evidence_dir(
            entries["evidence_dir"]
        )).pack(side="left")
        ttk.Button(path_row, text="Elegir carpeta de capturas…", command=lambda: self._choose_evidence_dir(
            entries["screenshots_dir"]
        )).pack(side="left", padx=6)
        descriptions = tk.BooleanVar(value=value.get("capture_descriptions", True))
        ttk.Checkbutton(evidence_tab, text="Pedir descripción después de cada captura en modo guiado",
                        variable=descriptions).pack(anchor="w", pady=6)
        edit_row = ttk.Frame(evidence_tab)
        edit_row.pack(fill="x", pady=4)
        ttk.Label(edit_row, text="Edición de capturas", width=24).pack(side="left")
        edit_mode = ttk.Combobox(edit_row, values=("none", "manual"), state="readonly")
        edit_mode.set("manual" if value.get("capture_edit_mode") == "voice" else value.get("capture_edit_mode", "none"))
        edit_mode.pack(side="left", fill="x", expand=True)
        self._tooltip(edit_mode, "none: sin editor; manual: herramientas con ratón.")
        include_cursor = tk.BooleanVar(value=value.get("include_cursor", False))
        highlight_clicks = tk.BooleanVar(value=value.get("highlight_clicks", False))
        ttk.Checkbutton(evidence_tab, text="Mostrar el cursor en las capturas",
                        variable=include_cursor).pack(anchor="w", pady=4)
        ttk.Checkbutton(evidence_tab, text="Resaltar el último clic fuera de CaptoTest",
                        variable=highlight_clicks).pack(anchor="w", pady=4)
        reports_tab = add_tab("Reportes", (
            ("report_header", "Encabezado", "Texto superior de Word, PDF y HTML. Tokens: {title}, {name}, "
                                            "{project}, {system}, {environment}, {build}, {executor}, {date}, {result}."),
            ("report_footer", "Pie de página", "Texto inferior de Word, PDF y HTML. Usa los mismos tokens."),
            ("report_footer_image", "PNG del pie", "Imagen PNG opcional junto al texto del pie de página."),
            ("report_theme", "Tema del reporte HTML", "auto (sigue al sistema), light (claro) o dark (oscuro)."),
        ))
        def choose_footer_image():
            path = filedialog.askopenfilename(parent=window, title="Elegir PNG del pie",
                                              filetypes=[("Imagen PNG", "*.png")])
            if path:
                entries["report_footer_image"].delete(0, "end")
                entries["report_footer_image"].insert(0, path)

        ttk.Button(reports_tab, text="Elegir PNG del pie…", command=choose_footer_image).pack(anchor="w", pady=4)
        ttk.Label(reports_tab, wraplength=650, text=(
            "Tokens disponibles: {title}, {name}, {project}, {system}, {environment}, {build}, "
            "{executor}, {date} y {result}. Word y PDF agregan además el número de página.")).pack(
                anchor="w", pady=(10, 0))
        if selected_tab == "reports":
            notebook.select(reports_tab)
        voice_page = ttk.Frame(notebook)
        notebook.add(voice_page, text="Voz")
        if selected_tab == "voice":
            notebook.select(voice_page)
        voice_canvas = tk.Canvas(voice_page, highlightthickness=0)
        voice_scroll = ttk.Scrollbar(voice_page, orient="vertical", command=voice_canvas.yview)
        voice_canvas.configure(yscrollcommand=voice_scroll.set)
        voice_scroll.pack(side="right", fill="y")
        voice_canvas.pack(side="left", fill="both", expand=True)
        voice_tab = ttk.Frame(voice_canvas, padding=12)
        voice_window = voice_canvas.create_window((0, 0), window=voice_tab, anchor="nw")
        voice_tab.bind("<Configure>", lambda event: voice_canvas.configure(scrollregion=voice_canvas.bbox("all")))
        voice_canvas.bind("<Configure>", lambda event: voice_canvas.itemconfigure(voice_window, width=event.width))
        ttk.Label(
            voice_tab,
            text=("Escribe frases separadas por coma. CaptoTest usa el modelo de voz "
                  "correspondiente al idioma seleccionado."),
            wraplength=650,
        ).pack(anchor="w", pady=(0, 8))
        ttk.Label(voice_tab, text=f"Modelo: {value.get('voice_model') or 'Predeterminado incluido/preparado'}",
                  wraplength=650).pack(anchor="w", pady=(0, 8))
        alias_labels = {
            "start": "Abrir nueva ejecución",
            "case": "Tipo: caso de prueba",
            "defect": "Tipo: defecto",
            "save_name": "Guardar/iniciar ejecución",
            "capture": "Capturar pantalla",
            "finding": "Marcar hallazgo",
            "pause": "Pausar ejecución",
            "resume": "Reanudar ejecución",
            "finish": "Finalizar y revisar",
            "save_description": "Guardar descripción",
            "skip_description": "Omitir descripción",
        }
        alias_entries = {}
        for action in alias_labels:
            row = ttk.Frame(voice_tab)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=alias_labels[action], width=26).pack(side="left")
            entry = ttk.Entry(row, width=70)
            entry.insert(0, ", ".join(value["aliases"].get(action, [])))
            entry.pack(side="left", fill="x", expand=True)
            self._tooltip(entry, "Frases exactas separadas por coma.")
            alias_entries[action] = entry
        ttk.Button(voice_tab, text="Editar configuración JSON…",
                   command=lambda: self.edit_config_json(window)).pack(anchor="w", pady=8)

        def save():
            nonlocal value
            try:
                for key, entry in entries.items():
                    value[key] = int(entry.get()) if key == "monitor" else entry.get()
                value["capture_descriptions"] = descriptions.get()
                value["capture_edit_mode"] = edit_mode.get()
                value["include_cursor"] = include_cursor.get()
                value["highlight_clicks"] = highlight_clicks.get()
                for action, entry in alias_entries.items():
                    value["aliases"][action] = [phrase.strip() for phrase in entry.get().split(",")
                                                if phrase.strip()]
                if not value["evidence_dir"].strip():
                    value["evidence_dir"] = ""
                language_changed = languages[language.get()] != value.get("language", "es")
                if language_changed:
                    import json
                    defaults = json.loads((resources() / "config.example.json").read_text(encoding="utf-8"))
                    value = switch_language(value, languages[language.get()], defaults["aliases"])
                save_config(value)
                self.configure_mouse_tracking()
                self.update_mode_hint()
                window.destroy()
                if language_changed:
                    if self.voice:
                        self.voice.stop()
                    self.mic_status.set("Micrófono detenido: reinicia CaptoTest para aplicar el idioma.")
                    messagebox.showinfo(
                        "Idioma / Language",
                        "Idioma guardado. Reinicia CaptoTest para aplicar el modelo y los comandos. "
                        "La traducción de la interfaz al inglés todavía está incompleta.",
                        parent=self.root,
                    )
            except (ValueError, OSError) as exc:
                messagebox.showerror("Configuración", str(exc), parent=window)

        footer = ttk.Frame(window, padding=(10, 0, 10, 10))
        footer.pack(fill="x")
        ttk.Button(footer, text="Guardar", command=save).pack(side="right")
        ttk.Button(footer, text="Cancelar", command=window.destroy).pack(side="right", padx=6)

    @staticmethod
    def _tooltip(widget, text):
        tip = tk.Toplevel(widget)
        tip.withdraw()
        tip.overrideredirect(True)
        label = ttk.Label(tip, text=text, padding=6, relief="solid", wraplength=320)
        label.pack()

        def show(event):
            tip.geometry(f"+{event.x_root + 12}+{event.y_root + 12}")
            tip.deiconify()

        widget.bind("<Enter>", show, add="+")
        widget.bind("<Leave>", lambda event: tip.withdraw(), add="+")
        widget.bind("<Destroy>", lambda event: tip.destroy() if tip.winfo_exists() else None, add="+")

    def _choose_evidence_dir(self, entry):
        folder = filedialog.askdirectory(title="Carpeta de evidencia", parent=self.root)
        if folder:
            entry.delete(0, "end")
            entry.insert(0, folder)

    def edit_config_json(self, parent):
        path = user_dir() / "config.json"
        content = path.read_text(encoding="utf-8") if path.exists() else ""
        if not content:
            import json
            from .config_translation import encode_config
            content = json.dumps(encode_config(config()), ensure_ascii=False, indent=2)
        editor = tk.Toplevel(parent)
        editor.title("Editar configuración JSON")
        editor.geometry("700x520")
        text = tk.Text(editor, wrap="none", undo=True)
        text.pack(fill="both", expand=True, padx=8, pady=8)
        text.insert("1.0", content)

        def save_json():
            import json
            try:
                updated = decode_config(json.loads(text.get("1.0", "end-1c")))
                validate_config(updated)
                previous_language = config().get("language", "es")
                new_language = updated.get("language", "es")
                language_changed = previous_language != new_language
                if language_changed:
                    updated["language"] = previous_language
                    defaults = json.loads((resources() / "config.example.json").read_text(encoding="utf-8"))
                    updated = switch_language(updated, new_language, defaults["aliases"])
                save_config(updated)
                if language_changed:
                    if self.voice:
                        self.voice.stop()
                    self.mic_status.set("Micrófono detenido: reinicia CaptoTest para aplicar el idioma.")
                    messagebox.showinfo("Configuración", "Idioma guardado. Reinicia CaptoTest para aplicarlo.",
                                        parent=editor)
                else:
                    messagebox.showinfo("Configuración", "JSON validado y guardado.", parent=editor)
                editor.destroy()
                parent.destroy()
            except (json.JSONDecodeError, ValueError, OSError) as exc:
                messagebox.showerror("Configuración", str(exc), parent=editor)

        ttk.Button(editor, text="Validar y guardar", command=save_json).pack(pady=(0, 8))

    def toggle_voice(self):
        if self.voice and self.voice.thread and self.voice.thread.is_alive():
            self.voice.stop()
            self.mic_status.set("Micrófono: detenido")
            return
        settings = config()
        self.voice = Voice(settings["voice_model"],
                           lambda text: self.root.after(0, self.on_voice, text),
                           lambda error: self.root.after(0, self.voice_error, error),
                           lambda status: self.root.after(0, self.voice_error, status),
                           language=settings.get("language", "es"))
        self.voice.start()
        self.mic_status.set("Micrófono: iniciando; preparando modelo si hace falta")

    def voice_error(self, error):
        self.mic_status.set(f"Micrófono: {error}")

    def on_voice(self, text):
        if getattr(self, "capture_audio_count", 0) or time.monotonic() < getattr(
            self, "capture_audio_until", 0
        ):
            return
        self.mic_status.set(f"Micrófono: escuchó «{text}»")
        aliases = config()["aliases"]
        action = action_for(text, aliases)

        editor = getattr(self, "image_editor", None)
        if editor and editor.window.winfo_exists():
            return

        if self.start_dialog and self.start_dialog.winfo_exists():
            if action == "case":
                self.start_type.set("case")
            elif action == "defect":
                self.start_type.set("defect")
            elif action in ("save_name", "save_description", "start"):
                self._save_start_dialog()
            elif action is None:
                current = self.start_name.get()
                self.start_name.set(f"{current} {text}".strip())
            else:
                self.mic_status.set("En nueva ejecución: dicta el nombre y di «guardar ejecución».")
            return

        if self.pending_capture is not None:
            close_description = getattr(self, "pending_description_close", None)
            if action in ("save_name", "save_description") and close_description:
                close_description(True)
            elif action == "skip_description" and close_description:
                close_description(False)
            elif action in ("finish", "pause", "resume") and close_description:
                self.pending_voice_action = action
                close_description(True)
            elif action is None:
                current = self.pending_capture.get()
                self.pending_capture.set(f"{current} {text}".strip())
            else:
                self.mic_status.set("En descripción: di «guardar descripción» u «omitir descripción».")
            return

        if action == "start":
            self.safe(self.start)
        elif action == "pause":
            self.safe(lambda: self.pause_resume(force_pause=True))
        elif action == "resume":
            self.safe(lambda: self.pause_resume(force_pause=False))
        elif action == "capture":
            self.safe(lambda: self.capture(str(uuid.uuid4())))
        elif action == "finding":
            self.safe(lambda: self.finding(str(uuid.uuid4())))
        elif action == "finish":
            self.safe(self.finish)
        elif action in ("case", "defect", "save_name", "save_description", "skip_description"):
            self.mic_status.set("Ese comando solo se usa dentro de su ventana correspondiente.")

    def help(self):
        base = resources() / "docs" / "html"
        language = str(config().get("language", "es"))
        path = base / language / "index.html"
        if not path.exists():
            path = base / "index.html"
        if not path.exists():
            raise FileNotFoundError(f"No se encontró la ayuda: {path}")
        webbrowser.open(path.as_uri())

    def to_tray(self):
        import pystray
        from PIL import Image, ImageDraw
        image = Image.new("RGB", (64, 64), "#16365b")
        ImageDraw.Draw(image).text((12, 20), "CT", fill="white")
        self.root.withdraw()
        self.icon = pystray.Icon("CaptoTest", image, "CaptoTest",
                                 menu=pystray.Menu(pystray.MenuItem("Abrir", lambda: self.root.after(0, self.restore)),
                                                   pystray.MenuItem("Salir", lambda: self.root.after(0, self.exit))))
        self.icon.run_detached()

    def restore(self):
        if self.icon:
            self.icon.stop()
            self.icon = None
        if self.chip and self.chip.winfo_exists():
            self.chip.withdraw()
        self.root.deiconify()
        self.root.lift()

    def exit(self):
        if self.print_screen_hotkey:
            try:
                self.print_screen_hotkey.stop()
            except (OSError, RuntimeError) as exc:
                messagebox.showerror("CaptoTest", str(exc), parent=self.root)
                return
        if self.mouse_tracker:
            try:
                self.mouse_tracker.stop()
            except (OSError, RuntimeError) as exc:
                messagebox.showerror("CaptoTest", str(exc), parent=self.root)
                return
        if self.voice:
            self.voice.stop()
        if self.icon:
            self.icon.stop()
        self.root.destroy()


def choose_initial_language(root):
    dialog = tk.Toplevel(root)
    dialog.title("CaptoTest — Idioma / Language")
    dialog.resizable(False, False)
    result = tk.StringVar(master=dialog, value="")
    frame = ttk.Frame(dialog, padding=24)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="Elige tu idioma / Choose your language").pack(pady=(0, 16))

    def choose(language):
        result.set(language)
        dialog.destroy()

    for label, language in (("Español", "es"), ("English", "en")):
        ttk.Button(frame, text=label, command=lambda lang=language: choose(lang)).pack(fill="x", pady=4)
    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    dialog.bind("<Escape>", lambda event: dialog.destroy())
    dialog.grab_set()
    root.wait_window(dialog)
    return result.get()


def launch(tray=False):
    root = tk.Tk()
    root.withdraw()
    if not any((user_dir() / name).exists() for name in ("config.json", "config.last-good.json")):
        language = choose_initial_language(root)
        if not language:
            root.destroy()
            return
        defaults = config()
        if not any((user_dir() / name).exists() for name in ("config.json", "config.last-good.json")):
            save_config(switch_language(defaults, language, defaults["aliases"]))
    app = App(root)
    root.deiconify()
    if tray:
        root.after(100, app.to_tray)
    root.mainloop()
