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

from . import __version__, build_commit
from .config_translation import decode_config, switch_language
from .design import PALETTE, apply_theme, resolve_theme
from .i18n import LocalizedValueError, text
from .reports import export
from .storage import (
    Store, capture_screen, config, default_evidence_dir, default_screenshots_dir,
    png_name, resources, save_config, save_screenshot, user_dir, validate_config,
)
from .voice import Voice, action_for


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
        self.last_screenshot = None
        self.capture_audio_count = 0
        self.capture_audio_until = 0.0
        self.suppress_chip = False
        self.language = config().get("language", "es")
        self.tr = lambda key, **values: text(key, self.language, **values)
        root.title("CaptoTest")
        icon = resources() / "assets" / "captotest.ico"
        if os.name == "nt":
            root.iconbitmap(str(icon))
        root.geometry("1000x780")
        root.minsize(780, 620)
        self.ui_theme = config().get("ui_theme", "auto")
        self.current_theme = resolve_theme(self.ui_theme)
        apply_theme(root, self.ui_theme)
        self.status = tk.StringVar()
        self.pill_text = tk.StringVar(value="● " + self.tr("waiting"))
        self.mic_status = tk.StringVar(value=self.tr("microphone_ready"))
        self._build_menu()

        header = tk.Frame(root, background=PALETTE["navy"])
        header.pack(fill="x")
        tk.Label(header, text="CaptoTest", background=PALETTE["navy"], foreground="white",
                 font=("Segoe UI Semibold", 18)).pack(side="left", padx=22, pady=10)
        self.mic_button = ttk.Button(header, style="Action.TButton", command=lambda: self.safe(self.toggle_voice))
        self.mic_button.pack(side="right", padx=20)
        tk.Label(header, textvariable=self.mic_status, background=PALETTE["navy"], foreground="white",
                 wraplength=340, justify="right").pack(side="right")
        tk.Frame(root, background=PALETTE["brand"], height=4).pack(fill="x")

        viewport = ttk.Frame(root)
        viewport.pack(fill="both", expand=True)
        canvas = tk.Canvas(viewport, highlightthickness=0, takefocus=True)
        scrollbar = ttk.Scrollbar(viewport, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        page = ttk.Frame(canvas, style="Page.TFrame", padding=(22, 18))
        page_window = canvas.create_window((0, 0), window=page, anchor="nw")
        page.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(page_window, width=event.width))
        canvas.bind("<Up>", lambda event: canvas.yview_scroll(-1, "units"))
        canvas.bind("<Down>", lambda event: canvas.yview_scroll(1, "units"))
        def scroll_page(event):
            if event.widget.winfo_toplevel() is root:
                canvas.yview_scroll(-int(event.delta / 120), "units")
        root.bind_all("<MouseWheel>", scroll_page, add="+")
        page.columnconfigure(0, weight=1)
        self.run_card = ttk.Frame(page, style="Card.TFrame", padding=22)
        self.run_card.grid(row=0, column=0, sticky="ew")
        self.run_card.columnconfigure(0, weight=1)
        self.run_name = ttk.Label(self.run_card, style="Status.TLabel", font=("Segoe UI Semibold", 18),
                                  wraplength=500)
        self.run_name.grid(row=0, column=0, sticky="w")
        self.run_status = ttk.Label(self.run_card, textvariable=self.status, style="Waiting.TLabel", wraplength=210)
        self.run_status.grid(row=0, column=1, sticky="e")
        self.summary = ttk.Frame(self.run_card, style="Card.TFrame")
        self.counts = ttk.Label(self.summary, style="Status.TLabel")
        self.counts.pack(side="left")
        self.findings = ttk.Label(self.summary, style="Status.TLabel")
        self.findings.pack(side="left")
        self.idle_actions = ttk.Frame(self.run_card, style="Card.TFrame")
        self.run_actions = ttk.Frame(self.run_card, style="Card.TFrame")

        def action(parent, key, callback, style="Action.TButton"):
            button = ttk.Button(parent, text=self.tr(key), style=style,
                                command=lambda: self.safe(callback))
            button.pack(side="left", padx=(0, 8), ipady=4)
            return button

        action(self.idle_actions, "start", self.start, "Primary.TButton")
        action(self.idle_actions, "take_single", self.screenshot_mode)
        self.capture_button = action(self.run_actions, "capture", self.capture, "Success.TButton")
        self.finding_button = action(self.run_actions, "finding", self.finding, "Warn.TButton")
        self.pause_button = action(self.run_actions, "pause", self.pause_resume)
        action(self.run_actions, "finish", self.finish, "Dark.TButton")
        self.feedback = ttk.Frame(page, style="Card.TFrame", padding=(22, 8))
        ttk.Label(self.feedback, text=self.tr("capture_saved"), style="Status.TLabel").pack(side="left")
        self.open_capture = ttk.Button(self.feedback, text=self.tr("open_capture"), style="Ghost.TButton")
        self.open_capture.pack(side="right")
        self.recent_card = ttk.Frame(page, style="Card.TFrame", padding=22)
        self.recent_stamp = None
        utilities = ttk.Frame(page, style="Page.TFrame")
        utilities.grid(row=3, column=0, sticky="ew", pady=(16, 0))
        action(utilities, "capture_panel", self.screenshot_panel)
        action(utilities, "open_evidence", self.open_session)
        action(utilities, "tray", self.to_tray)
        root.bind("<Unmap>", self._on_unmap, add="+")
        root.bind("<Map>", self._on_map, add="+")
        root.protocol("WM_DELETE_WINDOW", self.exit)
        self.refresh()
        root.after(250, lambda: self.toggle_voice() if self.voice is None else None)
        root.after(300, lambda: self.safe(self.configure_mouse_tracking))
        root.after(300, self.start_print_screen_hotkey)
        root.after(600, lambda: self.safe(self.show_voice_tips))
        root.after(3000, self.check_system_theme)

    def show_voice_tips(self):
        if not config().get("voice_tips", True):
            return
        window = tk.Toplevel(self.root)
        window.title(self.tr("voice_tips_title"))
        window.transient(self.root)
        window.resizable(False, False)
        content = ttk.Frame(window, padding=20)
        content.pack(fill="both", expand=True)
        ttk.Label(content, text=self.tr("voice_tips_body"), wraplength=420,
                  justify="left").pack(fill="x", pady=(0, 16))
        buttons = ttk.Frame(content)
        buttons.pack(fill="x")

        def dismiss():
            try:
                settings = config()
                settings["voice_tips"] = False
                save_config(settings)
            except (ValueError, OSError) as exc:
                messagebox.showerror(self.tr("voice_tips_title"), self.error_text(exc), parent=window)
                return
            window.destroy()

        ttk.Button(buttons, text=self.tr("voice_tips_later"), command=window.destroy).pack(side="left")
        ttk.Button(buttons, text=self.tr("voice_tips_dismiss"), command=dismiss).pack(side="right")
        window.bind("<Escape>", lambda event: window.destroy())

    def error_text(self, exc):
        return exc.localized(self.language) if isinstance(exc, LocalizedValueError) else str(exc)

    def check_system_theme(self):
        if self.ui_theme == "auto" and resolve_theme("auto") != self.current_theme:
            self.current_theme = resolve_theme("auto")
            apply_theme(self.root, self.ui_theme)
        self.root.after(3000, self.check_system_theme)

    def _build_menu(self):
        menubar = ttk.Frame(self.root, padding=(12, 4))
        menubar.pack(fill="x")
        file_menu = self._menu_button(menubar, self.tr("file"))
        file_menu.add_command(label=self.tr("capture_panel") + "…", command=lambda: self.safe(self.screenshot_panel))
        file_menu.add_command(label=self.tr("capture_mode") + "…", command=lambda: self.safe(self.screenshot_mode))
        file_menu.add_command(label=self.tr("first_capture"), command=lambda: self.safe(self.first_capture))
        file_menu.add_command(label=self.tr("open_evidence_menu") + "…", command=lambda: self.safe(self.open_session))
        file_menu.add_separator()
        file_menu.add_command(label=self.tr("exit"), command=self.exit)
        voice_menu = self._menu_button(menubar, self.tr("voice"))
        voice_menu.add_command(label=self.tr("voice_aliases_menu") + "…",
                               command=lambda: self.safe(lambda: self.settings("voice")))
        voice_menu.add_command(label=self.tr("microphone_test_title"), command=lambda: self.safe(self.first_capture_voice_hint))
        voice_menu.add_command(label=self.tr("microphone_toggle_menu"), command=lambda: self.safe(self.toggle_voice))
        config_menu = self._menu_button(menubar, self.tr("settings"))
        config_menu.add_command(label=self.tr("general_settings") + "…", command=lambda: self.safe(self.settings))
        config_menu.add_command(label=self.tr("report_settings") + "…",
                                command=lambda: self.safe(lambda: self.settings("reports")))
        help_menu = self._menu_button(menubar, self.tr("help"))
        help_menu.add_command(label=self.tr("help"), command=lambda: self.safe(self.help))
        help_menu.add_command(label=self.tr("about"), command=lambda: self.safe(self.about))

    def about(self):
        from PIL import Image, ImageTk

        window = tk.Toplevel(self.root)
        window.title(self.tr("about"))
        window.transient(self.root)
        window.bind("<Escape>", lambda event: window.destroy())
        width = min(560, window.winfo_screenwidth() - 40)
        height = min(650, window.winfo_screenheight() - 80)
        window.geometry(f"{width}x{height}")
        viewport = ttk.Frame(window)
        viewport.pack(fill="both", expand=True)
        canvas = tk.Canvas(viewport, highlightthickness=0, takefocus=True)
        scrollbar = ttk.Scrollbar(viewport, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        body = ttk.Frame(canvas, padding=24)
        body_window = canvas.create_window((0, 0), window=body, anchor="nw")
        body.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(body_window, width=event.width))
        canvas.bind("<Up>", lambda event: canvas.yview_scroll(-1, "units"))
        canvas.bind("<Down>", lambda event: canvas.yview_scroll(1, "units"))

        icon_path = resources() / "assets" / "captotest.ico"
        with Image.open(icon_path) as source:
            icon = source.convert("RGBA")
            icon.thumbnail((64, 64))
            photo = ImageTk.PhotoImage(icon, master=window)
        image_label = ttk.Label(body, image=photo)
        image_label.image = photo
        image_label.pack(pady=(0, 8))
        ttk.Label(body, text="CaptoTest", font=("Segoe UI Semibold", 21)).pack()
        ttk.Label(body, text=self.tr("about_version", version=__version__)).pack(pady=(2, 2))
        ttk.Label(body, text=f"Commit {build_commit()}", wraplength=width - 100).pack(pady=(0, 12))
        ttk.Separator(body).pack(fill="x", pady=6)
        ttk.Label(body, text=self.tr("about_author"), font=("Segoe UI Semibold", 11)).pack(anchor="w", pady=(8, 2))
        ttk.Label(body, text="Jessica Esquivel Betancourt").pack(anchor="w")
        ttk.Label(body, text=self.tr("about_description"), wraplength=width - 100, justify="left").pack(
            anchor="w", pady=(8, 12))
        ttk.Label(body, text=self.tr("about_customization"), font=("Segoe UI Semibold", 11)).pack(anchor="w")
        ttk.Label(body, text=self.tr("about_customization_text"), wraplength=width - 100, justify="left").pack(
            anchor="w", pady=(2, 10))
        for label, url in (
            (self.tr("about_repository"), "https://github.com/jessi0540/CaptoTest"),
            (self.tr("about_contribute"), "https://github.com/jessi0540/CaptoTest/blob/main/CONTRIBUTING.md"),
            (self.tr("about_donate"), "https://paypal.me/jessi0540"),
        ):
            ttk.Button(body, text=label, style="Action.TButton",
                       command=lambda target=url: self.safe(lambda: self.open_external(target))).pack(
                           fill="x", pady=3)
        ttk.Label(body, text=self.tr("for_testers")).pack(pady=(12, 4))
        ttk.Button(body, text=self.tr("close"), command=window.destroy).pack(pady=(4, 0))
        for widget in (canvas, body, *body.winfo_children()):
            widget.bind("<MouseWheel>", lambda event: canvas.yview_scroll(-int(event.delta / 120), "units"))

    def open_external(self, url):
        if not webbrowser.open(url):
            raise RuntimeError(self.tr("about_open_error", url=url))

    def _menu_button(self, parent, text):
        button = tk.Menubutton(parent, text=text, indicatoron=False, relief="flat",
                               background=PALETTE["bg"], foreground=PALETTE["ink"],
                               activebackground=PALETTE["soft"], activeforeground=PALETTE["ink"],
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
            tk.Button(chip, text=self.tr("maximize"), command=self.restore, background=PALETTE["brand"],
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
                self.tr("print_screen"), self.tr("hotkey_error", error=exc), parent=self.root
            )
            return
        self.root.after(100, self.poll_print_screen_hotkey)

    def poll_print_screen_hotkey(self):
        if self.print_screen_hotkey and self.print_screen_hotkey.error:
            messagebox.showerror(self.tr("print_screen"), str(self.print_screen_hotkey.error), parent=self.root)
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
            self.mic_status.set(self.tr("hotkey_close_window"))
            return
        if self.store.active():
            self.capture()
            return
        self.restore()
        dialog = tk.Toplevel(self.root)
        dialog.title(self.tr("print_screen"))
        dialog.transient(self.root)
        dialog.grab_set()
        body = ttk.Frame(dialog, padding=18)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=self.tr("hotkey_question")).pack(pady=(0, 10))
        ttk.Label(body, text=self.tr("hotkey_hint"),
                  wraplength=420).pack(pady=(0, 10))

        def choose(start_run):
            dialog.destroy()
            if start_run:
                self.start(capture_after_start=True)
            else:
                self.screenshot_mode()

        ttk.Button(body, text=self.tr("start_and_capture"), command=lambda: choose(True)).pack(fill="x", pady=3)
        ttk.Button(body, text=self.tr("standalone_capture"), command=lambda: choose(False)).pack(fill="x", pady=3)
        ttk.Button(body, text=self.tr("cancel"), command=dialog.destroy).pack(fill="x", pady=3)

    def grab_screen(self, target, monitor):
        settings = config()
        click_position = None
        if settings.get("highlight_clicks", False):
            tracker = self.mouse_tracker
            if not tracker or not tracker.thread or not tracker.thread.is_alive():
                detail = f": {tracker.error}" if tracker and tracker.error else ""
                raise RuntimeError(self.tr("click_tracking_error", detail=detail))
            click_position = tracker.position
            if click_position is None:
                self.mic_status.set(self.tr("no_click"))
        capture_screen(target, monitor, include_cursor=settings.get("include_cursor", False),
                       click_position=click_position)

    def _dismiss_capture_notice(self):
        if self.capture_notice and self.capture_notice.winfo_exists():
            self.capture_notice.destroy()
        self.capture_notice = None

    def _capture_saved(self, open_saved):
        def show_saved():
            self._dismiss_capture_notice()
            self.safe(open_saved)

        self.open_capture.configure(command=show_saved)
        self.feedback.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self._dismiss_capture_notice()
        announcement = self.tr("capture_saved")
        notice = tk.Toplevel(self.root)
        notice.overrideredirect(True)
        notice.attributes("-topmost", True)
        label = tk.Label(notice, text=f"✓  {announcement}", bg=PALETTE["navy"], fg="white",
                         font=("Segoe UI Semibold", 14), padx=24, pady=14)
        label.pack(side="left")
        ttk.Button(notice, text=self.tr("open_capture"), command=show_saved).pack(side="left")
        notice.update_idletasks()
        x = max(0, (notice.winfo_screenwidth() - notice.winfo_reqwidth()) // 2)
        notice.geometry(f"+{x}+30")
        self.capture_notice = notice

        notice.after(1800, notice.destroy)
        try:
            process = subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                 "$ErrorActionPreference = 'Stop'; $voice = New-Object -ComObject SAPI.SpVoice; "
                 f"[void]$voice.Speak('{announcement}')"],
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except OSError as exc:
            self.mic_status.set(self.tr("audio_notice_error", error=exc))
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
                    self.mic_status.set(self.tr("audio_notice_error", error=detail))

        self.root.after(200, check_audio)

    def first_capture_voice_hint(self):
        if not self.voice_running():
            self.toggle_voice()
        messagebox.showinfo(
            self.tr("microphone_test_title"),
            self.tr("microphone_test_help"),
            parent=self.root)

    def safe(self, callback):
        try:
            callback()
        except (ValueError, OSError, RuntimeError) as exc:
            messagebox.showerror("CaptoTest", self.error_text(exc), parent=self.root)

    def refresh(self):
        self.update_home()
        self.root.after(1500, self.refresh)

    def update_home(self):
        self.mic_button.configure(text=self.tr("stop_mic" if self.voice_running() else "start_mic"))
        try:
            session = self.store.active()
            if session:
                self.idle_actions.grid_remove()
                self.recent_card.grid_remove()
                self.summary.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 16))
                self.run_actions.grid(row=2, column=0, columnspan=2, sticky="w")
                paused = session.get("paused", False)
                state = self.tr("paused" if paused else "active")
                count = len(session["captures"])
                findings = len(session.get("findings", []))
                self.run_name.configure(text=session["name"])
                self.status.set(state)
                self.run_status.configure(style="Paused.TLabel" if paused else "Active.TLabel")
                self.pill_text.set(self.tr("status_count", state=state, count=count))
                self.counts.configure(text=self.tr("one_capture" if count == 1 else "many_captures", count=count))
                self.findings.configure(text="  ·  " + self.tr("one_finding" if findings == 1 else "many_findings",
                                                             count=findings),
                                        style="Finding.TLabel" if findings else "Status.TLabel")
                self.pause_button.configure(text=self.tr("resume" if paused else "pause"))
                for button in (self.capture_button, self.finding_button):
                    button.configure(state="disabled" if paused else "normal")
            else:
                self.run_actions.grid_remove()
                self.summary.grid_remove()
                self.idle_actions.grid(row=2, column=0, columnspan=2, sticky="w", pady=(16, 0))
                self.run_name.configure(text=self.tr("testing"))
                self.status.set(self.tr("waiting"))
                self.run_status.configure(style="Waiting.TLabel")
                self.pill_text.set("● " + self.tr("waiting"))
                self.show_recent()
        except (ValueError, OSError) as exc:
            self.run_status.configure(style="Waiting.TLabel")
            self.status.set(self.tr("read_error", error=exc))

    def show_recent(self):
        self.recent_card.grid(row=2, column=0, sticky="ew", pady=(16, 0))
        path = self.store.state_path
        stamp = path.stat().st_mtime_ns if path.exists() else 0
        if stamp == self.recent_stamp:
            return
        runs = self.store.recent()
        for child in self.recent_card.winfo_children():
            child.destroy()
        ttk.Label(self.recent_card, text=self.tr("recent"), style="Section.TLabel").pack(anchor="w")
        if not runs:
            ttk.Label(self.recent_card, text=self.tr("no_recent"), style="Hint.TLabel").pack(anchor="w", pady=8)
        for folder, session in runs:
            ttk.Separator(self.recent_card).pack(fill="x", pady=8)
            row = ttk.Frame(self.recent_card, style="Card.TFrame")
            row.pack(fill="x")
            ttk.Button(row, text=self.tr("open_folder"), style="Ghost.TButton",
                       command=lambda p=folder: self.safe(lambda: os.startfile(str(p)))).pack(side="right")
            if session["type"] == "case":
                ttk.Button(row, text=self.tr("repeat"), style="Ghost.TButton",
                           command=lambda run=session: self.safe(lambda: self.start(previous=run))).pack(
                               side="right", padx=8)
            ttk.Label(row, text=session["name"], style="Status.TLabel", wraplength=330).pack(anchor="w")
            date = session["started_at"][:16].replace("T", " ")
            ttk.Label(row, text=f"{date}  ·  {session['result']}", style="Hint.TLabel").pack(anchor="w")
        self.recent_stamp = stamp

    def voice_running(self):
        return bool(self.voice and self.voice.thread and self.voice.thread.is_alive()
                    and not self.voice.stop_event.is_set())

    def screenshot_panel(self):
        """Muestra las capturas independientes de las ejecuciones."""
        from PIL import Image, ImageTk

        folder = Path(config().get("screenshots_dir") or default_screenshots_dir()).expanduser()
        folder.mkdir(parents=True, exist_ok=True)
        window = tk.Toplevel(self.root)
        window.title(self.tr("capture_panel"))
        if os.name == "nt":
            window.iconbitmap(str(resources() / "assets" / "captotest.ico"))
        width = min(1100, window.winfo_screenwidth() - 40)
        height = min(760, window.winfo_screenheight() - 80)
        window.geometry(f"{width}x{height}")
        window.minsize(min(720, width), min(500, height))
        ttk.Label(window, text=self.tr("capture_panel"), style="PanelTitle.TLabel").pack(
            anchor="w", padx=20, pady=(16, 2))
        folder_label = ttk.Label(window, style="PanelHint.TLabel", wraplength=width - 60)
        folder_label.pack(anchor="w", padx=20)
        ttk.Label(window, text=self.tr("panel_hint"), style="PanelHint.TLabel",
                  wraplength=width - 60).pack(anchor="w", padx=20, pady=(4, 0))
        content = ttk.Frame(window, padding=(20, 12))
        content.columnconfigure(0, weight=1, minsize=180)
        content.columnconfigure(2, weight=3, minsize=260)
        content.rowconfigure(1, weight=1)
        ttk.Label(content, text=self.tr("panel_images"), style="PanelHeading.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 6))
        ttk.Label(content, text=self.tr("panel_preview"), style="PanelHeading.TLabel").grid(
            row=0, column=2, sticky="w", padx=(14, 0), pady=(0, 6))
        listing = tk.Listbox(content, exportselection=False, selectmode="extended", width=26,
                             borderwidth=0, highlightthickness=1, highlightbackground=PALETTE["line"],
                             activestyle="none")
        listing.grid(row=1, column=0, sticky="nsew")
        list_scrollbar = ttk.Scrollbar(content, orient="vertical", command=listing.yview)
        list_scrollbar.grid(row=1, column=1, sticky="ns")
        listing.configure(yscrollcommand=list_scrollbar.set)
        preview_frame = ttk.Frame(content)
        preview_frame.grid(row=1, column=2, sticky="nsew", padx=(14, 0))
        preview_frame.grid_propagate(False)
        preview = ttk.Label(preview_frame, text=self.tr("panel_select"), style="PanelPreview.TLabel")
        preview.place(relwidth=1, relheight=1)
        refresh_status = tk.StringVar()
        ttk.Label(window, textvariable=refresh_status, style="PanelHint.TLabel").pack(
            anchor="w", padx=20, pady=(3, 0))
        files = []
        last_rendered = None

        def refresh():
            nonlocal last_rendered, folder
            if not window.winfo_exists():
                return
            folder = Path(config().get("screenshots_dir") or default_screenshots_dir()).expanduser()
            folder.mkdir(parents=True, exist_ok=True)
            folder_label.configure(text=self.tr("panel_folder", path=folder))
            last_rendered = None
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
                preview.configure(image="", text=self.tr("panel_select"))
                preview.image = None
            refresh_status.set(self.tr("panel_count", count=len(files)))

        def show(_event=None):
            nonlocal last_rendered
            selection = listing.curselection()
            if not selection:
                return
            size = (max(1, preview_frame.winfo_width() - 24), max(1, preview_frame.winfo_height() - 24))
            render_key = (files[selection[0]], size)
            if render_key == last_rendered:
                return
            try:
                with Image.open(files[selection[0]]) as image:
                    image.thumbnail(size)
                    photo = ImageTk.PhotoImage(image.copy(), master=window)
                last_rendered = render_key
                preview.configure(image=photo, text="")
                preview.image = photo
            except (OSError, ValueError) as exc:
                messagebox.showerror(self.tr("capture_panel"), self.error_text(exc), parent=window)

        window.bind("<<ScreenshotsChanged>>", lambda event: refresh())

        def take_capture():
            self.screenshot_mode(parent=window)

        def rename_selected():
            selection = listing.curselection()
            if len(selection) != 1:
                raise ValueError(self.tr("rename_one"))
            index = selection[0]
            source = files[index]
            name = simpledialog.askstring(self.tr("rename"), self.tr("png_name"),
                                          initialvalue=source.stem, parent=window)
            if name is None:
                return
            target = folder / png_name(name)
            if target.name == source.name:
                return
            if target != source and target.exists():
                raise ValueError(self.tr("choose_new_name"))
            source.rename(target)
            files[index] = target
            if self.last_screenshot == source:
                self.last_screenshot = target
            self.refresh_screenshot_panels()

        listing.bind("<F2>", lambda event: self.safe(rename_selected))

        def open_selected():
            selection = listing.curselection()
            if not selection:
                raise ValueError(self.tr("select_to_open"))
            os.startfile(str(files[selection[0]]))

        def edit_selected():
            selection = listing.curselection()
            if len(selection) != 1:
                raise ValueError(self.tr("select_one_edit"))
            source_path = files[selection[0]]
            with Image.open(source_path) as source:
                image = source.copy()

            def save_edit(edited):
                target = filedialog.asksaveasfilename(
                    parent=self.image_editor.window, title=self.tr("save_edited_copy"), defaultextension=".png",
                    initialdir=str(folder), initialfile=f"{source_path.stem}_{self.tr('edited_suffix')}.png",
                    filetypes=[(self.tr("png_image"), "*.png")],
                )
                if not target:
                    return False
                target_path = Path(target)
                try:
                    stream = target_path.open("xb")
                except FileExistsError as exc:
                    raise ValueError(self.tr("choose_new_name")) from exc
                try:
                    with stream:
                        edited.save(stream, format="PNG")
                except (OSError, ValueError):
                    target_path.unlink(missing_ok=True)
                    raise
                refresh()

            self.open_image_editor(window, image, save_edit)

        def create_selected_report():
            selected = [files[index] for index in listing.curselection()]
            if not selected:
                raise ValueError(self.tr("select_for_document"))
            dialog = tk.Toplevel(window)
            dialog.title(self.tr("capture_report"))
            dialog.transient(window)
            dialog.grab_set()
            body = ttk.Frame(dialog, padding=16)
            body.pack(fill="both", expand=True)
            ttk.Label(body, text=self.tr("selected_screenshots", count=len(selected))).pack(anchor="w")
            ttk.Label(body, text=self.tr("name_label")).pack(anchor="w", pady=(10, 0))
            name = ttk.Entry(body, width=55)
            name.pack(fill="x")
            name.focus_set()
            kinds = {self.tr("case"): "case", self.tr("defect"): "defect",
                     self.tr("general_document"): "document"}
            ttk.Label(body, text=self.tr("type_label")).pack(anchor="w", pady=(10, 0))
            kind = ttk.Combobox(body, values=tuple(kinds), state="readonly")
            kind.set(self.tr("general_document"))
            kind.pack(fill="x")
            formats = {self.tr("all_formats"): "all", self.tr("only_word"): "docx",
                       self.tr("only_pdf"): "pdf", self.tr("only_html"): "html"}
            ttk.Label(body, text=self.tr("format_label")).pack(anchor="w", pady=(10, 0))
            format_ = ttk.Combobox(body, values=tuple(formats), state="readonly")
            format_.set(self.tr("all_formats"))
            format_.pack(fill="x")

            def create():
                chosen_format = formats[format_.get()]
                try:
                    if not name.get().strip():
                        raise ValueError(self.tr("document_name_required"))
                    result_folder, session = self.store.create_from_images(
                        kinds[kind.get()], name.get(), config(), selected
                    )
                except (ValueError, OSError, RuntimeError) as exc:
                    messagebox.showerror(self.tr("capture_report"), self.error_text(exc), parent=dialog)
                    return
                dialog.destroy()
                try:
                    reports = export(result_folder, session, chosen_format)
                except (ValueError, OSError, RuntimeError) as exc:
                    messagebox.showerror(self.tr("capture_report"),
                                         self.tr("report_failed", folder=result_folder, error=exc), parent=window)
                    return
                self.show_export_result(window, result_folder, reports)

            ttk.Button(body, text=self.tr("capture_report"), style="Primary.TButton", command=create).pack(pady=(14, 0))

        def compare_selected():
            from .image_comparison import compare_images

            selection = listing.curselection()
            if len(selection) != 2:
                raise ValueError(self.tr("select_two_compare"))
            first, second = (files[index] for index in selection)
            comparison, changed, total = compare_images(first, second)
            result = tk.Toplevel(window)
            result.title(self.tr("comparison_title"))
            ttk.Label(result, text=f"{first.name} → {second.name}", wraplength=800).pack(padx=10, pady=5)
            ttk.Label(result, text=self.tr("comparison_pixels", changed=changed, total=total,
                                          percent=changed / total)).pack()
            scaled = comparison.copy()
            scaled.thumbnail((int(result.winfo_screenwidth() * 0.8), int(result.winfo_screenheight() * 0.7)))
            photo = ImageTk.PhotoImage(scaled, master=result)
            image_label = ttk.Label(result, image=photo)
            image_label.image = photo
            image_label.pack(padx=10, pady=10)

            def save_comparison():
                target = filedialog.asksaveasfilename(
                    parent=result, title=self.tr("save_comparison"), defaultextension=".png",
                    initialdir=str(folder), initialfile=self.tr("comparison_filename"),
                    filetypes=[(self.tr("png_image"), "*.png")],
                )
                if not target:
                    return
                if Path(target).resolve() in (first.resolve(), second.resolve()):
                    raise ValueError(self.tr("comparison_new_file"))
                comparison.save(target, format="PNG")
                refresh()

            ttk.Button(result, text=self.tr("save_comparison") + "…",
                       command=lambda: self.safe(save_comparison)).pack(pady=(0, 10))

        listing.bind("<<ListboxSelect>>", show)
        preview_frame.bind("<Configure>", show)
        actions = ttk.Frame(window, padding=(16, 4, 16, 16))
        actions.pack(side="bottom", fill="x")
        for column in range(3):
            actions.columnconfigure(column, weight=1, uniform="panel_actions")
        for index, (label, callback, style) in enumerate((
            ("new_screenshot", take_capture, "Primary.TButton"),
            ("open_image", open_selected, "Action.TButton"),
            ("edit_screenshot", edit_selected, "Action.TButton"),
            ("compare_screenshots", compare_selected, "Action.TButton"),
            ("rename", rename_selected, "Action.TButton"),
            ("open_folder", lambda: os.startfile(str(folder)), "Action.TButton"),
            ("refresh", refresh, "Action.TButton"),
        )):
            ttk.Button(actions, text=self.tr(label), style=style,
                       command=lambda cb=callback: self.safe(cb)).grid(
                           row=index // 3, column=index % 3, sticky="ew", padx=4, pady=4)
        ttk.Button(actions, text=self.tr("capture_report"), style="Primary.TButton",
                   command=lambda: self.safe(create_selected_report)).grid(
                       row=2, column=1, columnspan=2, sticky="ew", padx=4, pady=4)
        content.pack(fill="both", expand=True)
        refresh()

    def show_export_result(self, parent, folder, reports):
        dialog = tk.Toplevel(parent)
        dialog.title(self.tr("document_created"))
        dialog.transient(parent)
        body = ttk.Frame(dialog, padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=self.tr("saved_folder", path=folder), wraplength=600).pack(anchor="w", pady=(0, 10))
        for path in reports:
            ttk.Button(body, text=self.tr("open_format", format=path.suffix.lstrip('.').upper()),
                       command=lambda p=path: self.safe(lambda: os.startfile(str(p)))).pack(fill="x", pady=2)
        ttk.Button(body, text=self.tr("open_folder"),
                   command=lambda: self.safe(lambda: os.startfile(str(folder)))).pack(fill="x", pady=2)
        ttk.Button(body, text=self.tr("close"), command=dialog.destroy).pack(fill="x", pady=(8, 0))

    def refresh_screenshot_panels(self):
        for window in self.root.winfo_children():
            if isinstance(window, tk.Toplevel):
                window.event_generate("<<ScreenshotsChanged>>")

    def screenshot_mode(self, parent=None):
        """Guarda una captura independiente o permite revisarla antes de guardarla."""
        from PIL import Image, ImageTk

        settings = config()
        monitor = settings["monitor"]
        folder = Path(settings.get("screenshots_dir") or default_screenshots_dir()).expanduser()
        previous_suppression = self.suppress_chip
        self.suppress_chip = True
        self._dismiss_capture_notice()
        if parent:
            parent.withdraw()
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
            if parent:
                parent.deiconify()
                parent.lift()

        suggested = datetime.now().strftime("Captura_%Y%m%d_%H%M%S.png")

        def saved(target):
            self.last_screenshot = target
            self.refresh_screenshot_panels()
            self._capture_saved(lambda: os.startfile(str(self.last_screenshot)))

        if settings.get("screenshot_save_mode", "review") == "quick":
            try:
                target = save_screenshot(screenshot, folder / suggested, unique=True)
            except OSError as exc:
                messagebox.showerror(self.tr("save_screenshot"), str(exc), parent=parent or self.root)
            else:
                saved(target)
                return

        preview = tk.Toplevel(parent or self.root)
        preview.title(self.tr("capture_preview_title"))
        preview.transient(parent or self.root)
        preview.grab_set()
        image_label = ttk.Label(preview)
        image_label.pack(padx=12, pady=(12, 0))
        size = ttk.Label(preview)
        size.pack(pady=6)

        def update_preview():
            scaled = screenshot.copy()
            scaled.thumbnail((int(preview.winfo_screenwidth() * 0.85),
                              max(120, preview.winfo_screenheight() - 310)))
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

        name_row = ttk.Frame(preview, padding=(12, 0, 12, 8))
        name_row.pack(fill="x")
        ttk.Label(name_row, text=self.tr("png_name")).pack(side="left", padx=(0, 8))
        filename = ttk.Entry(name_row, width=38)
        filename.insert(0, suggested)
        filename.pack(fill="x", expand=True)
        filename.selection_range(0, len(suggested) - 4)
        filename.focus_set()
        ttk.Label(preview, text=str(folder), wraplength=520).pack(pady=(0, 10))

        def save(as_copy=False):
            name = png_name(filename.get())
            if as_copy:
                chosen = filedialog.asksaveasfilename(
                    parent=preview, title=self.tr("save_screenshot"), defaultextension=".png",
                    initialdir=str(folder), initialfile=name,
                    filetypes=[(self.tr("png_image"), "*.png")],
                )
                if not chosen:
                    return
                target = Path(chosen)
                if target.suffix.lower() != ".png":
                    raise ValueError(self.tr("png_extension"))
                target = save_screenshot(screenshot, target, overwrite=True)
            else:
                try:
                    target = save_screenshot(screenshot, folder / name, unique=name == suggested)
                except FileExistsError as exc:
                    raise ValueError(self.tr("choose_new_name")) from exc
            preview.destroy()
            saved(target)

        filename.bind("<Return>", lambda event: self.safe(save))
        buttons = ttk.Frame(preview, padding=(12, 0, 12, 12))
        buttons.pack()
        ttk.Button(buttons, text=self.tr("save_png"), style="Primary.TButton",
                   command=lambda: self.safe(save)).pack(side="left", padx=4)
        ttk.Button(buttons, text=self.tr("save_as"),
                   command=lambda: self.safe(lambda: save(True))).pack(side="left", padx=4)
        manual_button = ttk.Button(buttons, text=self.tr("edit_manual"), command=lambda: self.safe(edit))
        manual_button.pack(side="left", padx=4)
        self._tooltip(manual_button, self.tr("edit_manual_hint"))
        ttk.Button(buttons, text=self.tr("discard"), command=preview.destroy).pack(side="left", padx=4)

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

    def first_capture(self):
        settings = config()
        monitor = simpledialog.askinteger(
            self.tr("sample_capture"), self.tr("monitor_prompt"),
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
        self._capture_saved(lambda: os.startfile(str(path)))
        messagebox.showinfo(self.tr("sample_capture"), self.tr("saved_at", path=path), parent=self.root)

    def start(self, capture_after_start=False, previous=None):
        if self.store.active():
            raise ValueError(self.tr("already_active"))
        if self.start_dialog and self.start_dialog.winfo_exists():
            self.start_dialog.lift()
            return
        dialog = tk.Toplevel(self.root)
        self.capture_after_start = capture_after_start
        dialog.title(self.tr("new_run"))
        dialog.minsize(640, 460)
        dialog.protocol("WM_DELETE_WINDOW", lambda: self._close_start_dialog(dialog))
        self.start_dialog = dialog
        self.start_type = tk.StringVar(value="case")
        self.start_name = tk.StringVar(value=previous["name"] if previous else "")
        settings = config()
        profile = previous["profile"] if previous else settings
        self.start_fields = {key: tk.StringVar(value=profile.get(key, settings.get(key, "")))
                             for key in ("system", "environment")}
        aliases = settings["aliases"]
        body = ttk.Frame(dialog, padding=20)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=self.tr("new_run"), font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Label(body, text=self.tr("choose_run_type", case=aliases["case"][0], defect=aliases["defect"][0]),
                  wraplength=560).pack(anchor="w", pady=(8, 12))
        ttk.Radiobutton(body, text=self.tr("case"), value="case", variable=self.start_type).pack(anchor="w")
        ttk.Radiobutton(body, text=self.tr("defect"), value="defect", variable=self.start_type).pack(anchor="w")
        ttk.Radiobutton(body, text=self.tr("general_document"), value="document", variable=self.start_type).pack(anchor="w")
        ttk.Label(body, text=self.tr("name_prompt", save=aliases["save_name"][0])).pack(
            anchor="w", pady=(14, 4))
        entry = ttk.Entry(body, textvariable=self.start_name, width=68)
        entry.pack(fill="x")
        entry.focus_set()
        for key, variable in self.start_fields.items():
            ttk.Label(body, text=self.tr(key)).pack(anchor="w", pady=(8, 0))
            ttk.Entry(body, textvariable=variable).pack(fill="x")
        buttons = ttk.Frame(body)
        buttons.pack(fill="x", pady=(18, 0))
        ttk.Button(buttons, text=self.tr("start_button"), command=self._save_start_dialog).pack(side="right")
        ttk.Button(buttons, text=self.tr("cancel"), command=lambda: self._close_start_dialog(dialog)).pack(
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
            messagebox.showerror(self.tr("new_run"), self.tr("missing_name"),
                                 parent=self.start_dialog)
            return
        try:
            profile = config()
            profile.update({key: value.get().strip() for key, value in self.start_fields.items()})
            self.store.start(self.start_type.get(), name, profile)
        except (ValueError, OSError, RuntimeError) as exc:
            messagebox.showerror(self.tr("new_run"), self.error_text(exc), parent=self.start_dialog)
            return
        dialog = self.start_dialog
        capture_after_start = self.capture_after_start
        self._close_start_dialog(dialog)
        self.feedback.grid_remove()
        self.update_home()
        if capture_after_start:
            self.root.iconify()
            self.root.after(350, lambda: self.safe(self.capture))

    def capture(self, event_id=None):
        session = self.store.active()
        if not session:
            raise ValueError(self.tr("no_active_run"))
        item = self._without_chip(lambda: self.store.capture(event_id=event_id, grabber=self.grab_screen))
        self.session_capture_saved(session["id"], item["id"])
        edit_mode = session["profile"].get("capture_edit_mode", "none")
        if edit_mode != "none":
            self.edit_session_capture(item)
        if session["profile"]["mode"] == "guided" and session["profile"].get("capture_descriptions", True):
            self.describe(item["id"])

    def session_capture_saved(self, session_id, capture_id):
        def open_saved():
            folder, session = self.store.get(session_id)
            capture = next(item for item in session["captures"] if item["id"] == capture_id)
            os.startfile(str(folder / capture["file"]))

        self._capture_saved(open_saved)
        self.update_home()

    def describe(self, capture_id):
        dialog = tk.Toplevel(self.root)
        dialog.title(self.tr("description_title"))
        dialog.geometry("700x300")
        aliases = config()["aliases"]
        ttk.Label(dialog, text=self.tr("description_prompt", save=aliases["save_description"][0],
                                       skip=aliases["skip_description"][0]),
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
                    messagebox.showerror(self.tr("description"), self.error_text(exc), parent=dialog)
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
                messagebox.showerror(self.tr("description"), self.error_text(exc), parent=dialog)
                return
            close(True)

        ttk.Button(dialog, text=self.tr("save_description"), command=lambda: close(True)).pack(pady=5)
        ttk.Button(dialog, text=self.tr("skip"), command=lambda: close(False)).pack()
        ttk.Button(dialog, text=self.tr("disable_descriptions_run"),
                   command=lambda: disable_descriptions(False)).pack(pady=5)
        ttk.Button(dialog, text=self.tr("disable_descriptions_future"),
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
            raise ValueError(self.tr("no_active_run"))
        item = self._without_chip(
            lambda: self.store.capture(finding=True, event_id=event_id, grabber=self.grab_screen)
        )
        self.session_capture_saved(session["id"], item["id"])
        edit_mode = session["profile"].get("capture_edit_mode", "none")
        if edit_mode != "none":
            self.edit_session_capture(item)
        if session["profile"]["mode"] == "guided" and session["profile"].get("capture_descriptions", True):
            self.describe(item["id"])

    def pause_resume(self, force_pause=None):
        session = self.store.active()
        if not session:
            raise ValueError(self.tr("no_active_pause"))
        if force_pause is True or (force_pause is None and not session.get("paused")):
            self.store.pause()
        else:
            self.store.resume()
        self.update_home()

    def finish(self):
        folder, session = self.store.get()
        review = tk.Toplevel(self.root)
        review.title(self.tr("review_title"))
        review.geometry(f"{min(980, review.winfo_screenwidth() - 80)}x"
                        f"{min(700, review.winfo_screenheight() - 100)}")
        review.minsize(min(760, review.winfo_screenwidth() - 80),
                       min(520, review.winfo_screenheight() - 100))
        ttk.Label(review, text=self.tr("review_count", name=session["name"], count=len(session["captures"]))).pack()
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
        result = ttk.Combobox(review, values=[self.tr(key) for key in
                              ("result_passed", "result_failed", "result_blocked", "result_not_run", "result_open")],
                              state="normal")
        if session["type"] == "document":
            result.set(self.tr("result_not_applicable"))
        else:
            ttk.Label(review, text=self.tr("result_label")).pack()
            result.pack()

        def complete(report):
            try:
                if not result.get().strip():
                    raise ValueError(self.tr("result_required"))
                for capture_id, value in entries:
                    self.store.describe(capture_id, value.get())
                out_folder, out_session = self.store.finish(result.get())
                self.feedback.grid_remove()
                self.update_home()
                review.destroy()
                if report:
                    export(out_folder, out_session, report)
                messagebox.showinfo(self.tr("run_finished"), self.tr("saved_at", path=out_folder), parent=self.root)
            except (ValueError, OSError, RuntimeError) as exc:
                messagebox.showerror("CaptoTest", self.error_text(exc),
                                     parent=review if review.winfo_exists() else self.root)

        def create_defect():
            if not session["findings"]:
                messagebox.showerror(self.tr("defect"), self.tr("no_findings"), parent=review)
                return
            dialog = tk.Toplevel(review)
            dialog.title(self.tr("create_defect"))
            dialog.transient(review)
            dialog.geometry(f"{min(780, dialog.winfo_screenwidth() - 80)}x"
                            f"{min(680, dialog.winfo_screenheight() - 80)}")
            dialog.grab_set()
            body = ttk.Frame(dialog, padding=16)
            body.pack(fill="both", expand=True)
            body.columnconfigure(1, weight=1)
            body.rowconfigure(3, weight=1)
            body.rowconfigure(4, weight=1)
            ttk.Label(body, text=self.tr("finding_label")).grid(row=0, column=0, sticky="w", pady=4)
            finding_choice = ttk.Combobox(body, state="readonly",
                                          values=[self.tr("finding_number", number=i)
                                                  for i in range(1, len(session["findings"]) + 1)])
            finding_choice.current(0)
            finding_choice.grid(row=0, column=1, sticky="ew", pady=4)
            ttk.Label(body, text=self.tr("capture_numbers")).grid(row=1, column=0, sticky="w", pady=4)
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
            ttk.Label(body, text=self.tr("title_label")).grid(row=2, column=0, sticky="w", pady=4)
            title = ttk.Entry(body)
            title.grid(row=2, column=1, sticky="ew", pady=4)
            ttk.Label(body, text=self.tr("expected_label")).grid(row=3, column=0, sticky="nw", pady=4)
            expected = tk.Text(body, height=4, wrap="word")
            expected.grid(row=3, column=1, sticky="nsew", pady=4)
            ttk.Label(body, text=self.tr("actual_label")).grid(row=4, column=0, sticky="nw", pady=4)
            actual = tk.Text(body, height=4, wrap="word")
            actual.grid(row=4, column=1, sticky="nsew", pady=4)
            levels = tuple(self.tr(key) for key in ("level_low", "level_medium", "level_high", "level_critical"))
            ttk.Label(body, text=self.tr("severity_label")).grid(row=5, column=0, sticky="w", pady=4)
            severity = ttk.Combobox(body, values=levels, state="readonly")
            severity.current(1)
            severity.grid(row=5, column=1, sticky="ew", pady=4)
            ttk.Label(body, text=self.tr("criticality_label")).grid(row=6, column=0, sticky="w", pady=4)
            criticality = ttk.Combobox(body, values=levels, state="readonly")
            criticality.current(1)
            criticality.grid(row=6, column=1, sticky="ew", pady=4)
            ttk.Label(body, text=self.tr("priority_label")).grid(row=7, column=0, sticky="w", pady=4)
            priority = ttk.Entry(body)
            priority.grid(row=7, column=1, sticky="ew", pady=4)

            def save_defect():
                try:
                    indexes = [int(n.strip()) for n in selection.get().split(",")]
                    if any(n < 1 or n > len(session["captures"]) for n in indexes):
                        raise ValueError(self.tr("invalid_capture_number"))
                    finding = session["findings"][finding_choice.current()]
                    self.store.create_defect(
                        finding["id"], [session["captures"][n - 1]["id"] for n in indexes],
                        title.get(), expected.get("1.0", "end-1c"), actual.get("1.0", "end-1c"),
                        severity.get(), priority.get(), criticality.get(),
                    )
                except (ValueError, OSError) as exc:
                    messagebox.showerror(self.tr("defect"), self.error_text(exc), parent=dialog)
                    return
                dialog.destroy()
                messagebox.showinfo(self.tr("defect"), self.tr("defect_saved"), parent=review)

            buttons = ttk.Frame(body)
            buttons.grid(row=8, column=0, columnspan=2, sticky="e", pady=(12, 0))
            ttk.Button(buttons, text=self.tr("cancel"), command=dialog.destroy).pack(side="left", padx=4)
            ttk.Button(buttons, text=self.tr("save_defect"), command=save_defect).pack(side="left", padx=4)
            title.focus_set()

        buttons = ttk.Frame(review)
        buttons.pack(side="bottom", fill="x")
        for column in range(2):
            buttons.columnconfigure(column, weight=1)
        for index, (text, command) in enumerate((
            (self.tr("defect_from_finding"), create_defect),
            (self.tr("create_reports"), lambda: complete("all")),
            (self.tr("html_only_report"), lambda: complete("html")),
            (self.tr("keep_captures"), lambda: complete(False)),
            (self.tr("return_to_run"), review.destroy),
        )):
            ttk.Button(buttons, text=text, command=command).grid(
                row=index // 2, column=index % 2, sticky="ew", padx=5, pady=4)
        content_area.pack(side="top", fill="both", expand=True)

    def open_session(self):
        folder = Path(config().get("evidence_dir") or default_evidence_dir()).expanduser()
        path = filedialog.askopenfilename(title=self.tr("open_evidence_title"), initialdir=str(folder),
                                          filetypes=[(self.tr("manifest"), "session.json")])
        if not path:
            return
        from .storage import read_json
        folder = Path(path).parent
        session = read_json(Path(path))
        if messagebox.askyesno(self.tr("evidence"), self.tr("evidence_export_question", name=session["name"]),
                               parent=self.root):
            export(folder, session, "all")
            messagebox.showinfo(self.tr("evidence"), self.tr("reports_saved", path=folder), parent=self.root)

    def settings(self, selected_tab=None):
        value = config()
        window = tk.Toplevel(self.root)
        window.title(self.tr("settings"))
        window.geometry("800x680")
        footer = ttk.Frame(window, padding=(10, 0, 10, 10))
        footer.pack(side="bottom", fill="x")
        notebook = ttk.Notebook(window)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)
        entries = {}
        choices = {
            "screenshot_save_mode": {self.tr("review_save"): "review", self.tr("quick_save"): "quick"},
            "mode": {self.tr("mode_guided"): "guided", self.tr("mode_meeting"): "meeting"},
            "capture_edit_mode": {self.tr("edit_off"): "none", self.tr("edit_manual_option"): "manual"},
        }

        def add_tab(title, fields):
            tab = ttk.Frame(notebook, padding=12)
            notebook.add(tab, text=title)
            for key, label, tip in fields:
                row = ttk.Frame(tab)
                row.pack(fill="x", pady=4)
                ttk.Label(row, text=label, width=24).pack(side="left")
                if key in choices:
                    options = choices[key]
                    current = value.get(key)
                    if key == "capture_edit_mode" and current == "voice":
                        current = "manual"
                    entry = ttk.Combobox(row, values=tuple(options), state="readonly")
                    codes = list(options.values())
                    entry.current(codes.index(current) if current in codes else 0)
                else:
                    entry = ttk.Entry(row, width=58)
                    entry.insert(0, str(value.get(key, "")))
                entry.pack(side="left", fill="x", expand=True)
                self._tooltip(entry, tip)
                entries[key] = entry
            return tab

        profile_tab = add_tab(self.tr("profile"), tuple(
            (key, self.tr(key), self.tr(key + "_tip"))
            for key in ("project", "system", "module", "environment", "build", "executor", "role")
        ))
        language_row = ttk.Frame(profile_tab)
        language_row.pack(fill="x", pady=4)
        ttk.Label(language_row, text="Idioma / Language", width=24).pack(side="left")
        languages = {"Español": "es", "English": "en"}
        language = ttk.Combobox(language_row, values=tuple(languages), state="readonly")
        language.set("English" if value.get("language", "es") == "en" else "Español")
        language.pack(side="left", fill="x", expand=True)
        theme_row = ttk.Frame(profile_tab)
        theme_row.pack(fill="x", pady=4)
        ttk.Label(theme_row, text=self.tr("theme"), width=24).pack(side="left")
        themes = {self.tr("theme_auto"): "auto", self.tr("theme_light"): "light", self.tr("theme_dark"): "dark"}
        theme = ttk.Combobox(theme_row, values=tuple(themes), state="readonly")
        theme.set(next(label for label, key in themes.items() if key == value.get("ui_theme", "auto")))
        theme.pack(side="left", fill="x", expand=True)
        self._tooltip(theme, self.tr("theme_hint"))
        evidence_tab = add_tab(self.tr("evidence"), tuple(
            (key, self.tr(key), self.tr(key + "_tip"))
            for key in ("monitor", "mode", "capture_edit_mode", "screenshot_save_mode",
                        "evidence_dir", "screenshots_dir", "folder_pattern")
        ))
        path_row = ttk.Frame(evidence_tab)
        path_row.pack(fill="x", pady=(4, 0))
        ttk.Label(path_row, text=" ", width=24).pack(side="left")
        ttk.Button(path_row, text=self.tr("choose_folder"), command=lambda: self._choose_evidence_dir(
            entries["evidence_dir"]
        )).pack(side="left")
        ttk.Button(path_row, text=self.tr("choose_screenshot_folder"), command=lambda: self._choose_evidence_dir(
            entries["screenshots_dir"]
        )).pack(side="left", padx=6)
        descriptions = tk.BooleanVar(value=value.get("capture_descriptions", True))
        ttk.Checkbutton(evidence_tab, text=self.tr("ask_descriptions"),
                        variable=descriptions).pack(anchor="w", pady=6)
        include_cursor = tk.BooleanVar(value=value.get("include_cursor", False))
        highlight_clicks = tk.BooleanVar(value=value.get("highlight_clicks", False))
        ttk.Checkbutton(evidence_tab, text=self.tr("include_cursor"),
                        variable=include_cursor).pack(anchor="w", pady=4)
        ttk.Checkbutton(evidence_tab, text=self.tr("highlight_clicks"),
                        variable=highlight_clicks).pack(anchor="w", pady=4)
        reports_tab = add_tab(self.tr("reports"), (
            ("report_header", self.tr("header"), self.tr("header_tip")),
            ("report_footer", self.tr("footer"), self.tr("footer_tip")),
            ("report_footer_image", self.tr("footer_image"), self.tr("footer_image_tip")),
            ("report_theme", self.tr("report_theme"), self.tr("report_theme_tip")),
        ))
        def choose_footer_image():
            path = filedialog.askopenfilename(parent=window, title=self.tr("png_title"),
                                              filetypes=[(self.tr("png_type"), "*.png")])
            if path:
                entries["report_footer_image"].delete(0, "end")
                entries["report_footer_image"].insert(0, path)

        ttk.Button(reports_tab, text=self.tr("choose_png"), command=choose_footer_image).pack(anchor="w", pady=4)
        ttk.Label(reports_tab, wraplength=650, text=self.tr("tokens_tip")).pack(
                anchor="w", pady=(10, 0))
        if selected_tab == "reports":
            notebook.select(reports_tab)
        voice_page = ttk.Frame(notebook)
        notebook.add(voice_page, text=self.tr("voice"))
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
            text=self.tr("voice_help"),
            wraplength=650,
        ).pack(anchor="w", pady=(0, 8))
        ttk.Label(voice_tab, text=self.tr("voice_model", model=value.get("voice_model") or self.tr("default_model")),
                  wraplength=650).pack(anchor="w", pady=(0, 8))
        voice_tips = tk.BooleanVar(value=value.get("voice_tips", True))
        ttk.Checkbutton(voice_tab, text=self.tr("voice_tips_setting"),
                        variable=voice_tips).pack(anchor="w", pady=(0, 8))
        alias_labels = {action: self.tr("alias_" + action) for action in (
            "start", "case", "defect", "save_name", "capture", "finding", "pause", "resume", "finish",
            "save_description", "skip_description",
        )}
        alias_entries = {}
        for action in alias_labels:
            row = ttk.Frame(voice_tab)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=alias_labels[action], width=26).pack(side="left")
            entry = ttk.Entry(row, width=70)
            entry.insert(0, ", ".join(value["aliases"].get(action, [])))
            entry.pack(side="left", fill="x", expand=True)
            self._tooltip(entry, self.tr("alias_tip"))
            alias_entries[action] = entry
        ttk.Button(voice_tab, text=self.tr("edit_json"),
                   command=lambda: self.edit_config_json(window)).pack(anchor="w", pady=8)

        def save():
            nonlocal value
            try:
                for key, entry in entries.items():
                    if key in choices:
                        value[key] = choices[key][entry.get()]
                    else:
                        value[key] = int(entry.get()) if key == "monitor" else entry.get()
                value["capture_descriptions"] = descriptions.get()
                value["include_cursor"] = include_cursor.get()
                value["highlight_clicks"] = highlight_clicks.get()
                value["voice_tips"] = voice_tips.get()
                value["ui_theme"] = themes[theme.get()]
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
                self.ui_theme = value["ui_theme"]
                self.refresh_screenshot_panels()
                self.current_theme = resolve_theme(self.ui_theme)
                apply_theme(self.root, self.ui_theme)
                self.configure_mouse_tracking()
                window.destroy()
                if language_changed:
                    if self.voice:
                        self.voice.stop()
                    self.mic_status.set(text("restart_microphone", value["language"]))
                    messagebox.showinfo(
                        "Idioma / Language",
                        text("restart_language", value["language"]),
                        parent=self.root,
                    )
            except (ValueError, OSError) as exc:
                messagebox.showerror(self.tr("settings"), self.error_text(exc), parent=window)

        ttk.Button(footer, text=self.tr("save"), command=save).pack(side="right")
        ttk.Button(footer, text=self.tr("cancel"), command=window.destroy).pack(side="right", padx=6)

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
        folder = filedialog.askdirectory(title=self.tr("evidence_dir"), parent=self.root)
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
        editor.title(self.tr("edit_json_title"))
        editor.geometry("700x520")
        editor_text = tk.Text(editor, wrap="none", undo=True)
        editor_text.pack(fill="both", expand=True, padx=8, pady=8)
        editor_text.insert("1.0", content)

        def save_json():
            import json
            try:
                updated = decode_config(json.loads(editor_text.get("1.0", "end-1c")))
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
                    self.mic_status.set(text("restart_microphone", new_language))
                    messagebox.showinfo(text("settings", new_language),
                                        text("restart_language", new_language), parent=editor)
                else:
                    messagebox.showinfo(self.tr("settings"), self.tr("json_saved"), parent=editor)
                editor.destroy()
                parent.destroy()
            except (json.JSONDecodeError, ValueError, OSError) as exc:
                messagebox.showerror(self.tr("settings"), self.error_text(exc), parent=editor)

        ttk.Button(editor, text=self.tr("validate_save"), command=save_json).pack(pady=(0, 8))

    def toggle_voice(self):
        if self.voice_running():
            self.voice.stop()
            self.mic_status.set(self.tr("microphone_stopped"))
            self.mic_button.configure(text=self.tr("start_mic"))
            return
        settings = config()
        self.voice = Voice(settings["voice_model"],
                           lambda text: self.root.after(0, self.on_voice, text),
                           lambda error: self.root.after(0, self.voice_error, error),
                           lambda status: self.root.after(0, self.voice_error, status),
                           language=settings.get("language", "es"))
        self.voice.start()
        self.mic_button.configure(text=self.tr("stop_mic"))
        self.mic_status.set(self.tr("microphone_starting"))

    def voice_error(self, error):
        self.mic_status.set(self.tr("microphone_error", error=error))

    def on_voice(self, text):
        if getattr(self, "capture_audio_count", 0) or time.monotonic() < getattr(
            self, "capture_audio_until", 0
        ):
            return
        self.mic_status.set(self.tr("microphone_heard", heard=text))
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
                self.mic_status.set(self.tr("voice_name_hint", save=aliases["save_name"][0]))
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
                self.mic_status.set(self.tr("voice_description_hint", save=aliases["save_description"][0],
                                            skip=aliases["skip_description"][0]))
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
            self.mic_status.set(self.tr("voice_wrong_window"))

    def help(self):
        base = resources() / "docs" / "html"
        language = str(config().get("language", "es"))
        path = base / language / "index.html"
        if not path.exists():
            path = base / "index.html"
        if not path.exists():
            raise FileNotFoundError(self.tr("help_not_found", path=path))
        webbrowser.open(path.as_uri())

    def to_tray(self):
        import pystray
        from PIL import Image, ImageDraw
        image = Image.new("RGB", (64, 64), "#16365b")
        ImageDraw.Draw(image).text((12, 20), "CT", fill="white")
        self.root.withdraw()
        self.icon = pystray.Icon("CaptoTest", image, "CaptoTest",
                                 menu=pystray.Menu(pystray.MenuItem(self.tr("open"), lambda: self.root.after(0, self.restore)),
                                                   pystray.MenuItem(self.tr("exit"), lambda: self.root.after(0, self.exit))))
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
                messagebox.showerror("CaptoTest", self.error_text(exc), parent=self.root)
                return
        if self.mouse_tracker:
            try:
                self.mouse_tracker.stop()
            except (OSError, RuntimeError) as exc:
                messagebox.showerror("CaptoTest", self.error_text(exc), parent=self.root)
                return
        if self.voice:
            self.voice.stop()
        if self.icon:
            self.icon.stop()
        self.root.destroy()


def choose_initial_language(root):
    apply_theme(root, "auto")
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
