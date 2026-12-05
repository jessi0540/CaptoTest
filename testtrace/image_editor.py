"""Edición de capturas sobre una copia de la imagen."""
import math
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageTk


TOOLS = {
    "circle": "Círculo",
    "rectangle": "Rectángulo",
    "arrow": "Flecha",
    "text": "Texto",
    "crop": "Recortar",
    "blur": "Desenfocar",
}
ENGLISH_TOOLS = {
    "circle": "Circle", "rectangle": "Rectangle", "arrow": "Arrow", "text": "Text",
    "crop": "Crop", "blur": "Blur",
}


def apply_edit(image, tool, start, end, text="", language="es"):
    """Devuelve una imagen nueva; las coordenadas están en píxeles originales."""
    result = image.copy()
    width, height = result.size
    x1, y1 = (max(0, min(width, int(start[0]))), max(0, min(height, int(start[1]))))
    x2, y2 = (max(0, min(width, int(end[0]))), max(0, min(height, int(end[1]))))
    box = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
    if tool == "arrow" and (x1, y1) == (x2, y2):
        raise ValueError("Select the start and end of the arrow." if language == "en"
                         else "Selecciona el inicio y el fin de la flecha.")
    if tool not in ("text", "arrow") and (box[0] == box[2] or box[1] == box[3]):
        raise ValueError("Select an area of the image." if language == "en"
                         else "Selecciona una zona de la imagen.")
    if tool == "crop":
        return result.crop(box)
    if tool == "blur":
        result.paste(result.crop(box).filter(ImageFilter.GaussianBlur(radius=12)), box)
        return result
    draw = ImageDraw.Draw(result)
    line_width = max(3, round(min(width, height) / 300))
    if tool == "circle":
        draw.ellipse(box, outline="red", width=line_width)
    elif tool == "rectangle":
        draw.rectangle(box, outline="red", width=line_width)
    elif tool == "arrow":
        draw.line((x1, y1, x2, y2), fill="red", width=line_width)
        angle = math.atan2(y2 - y1, x2 - x1)
        length = max(15, line_width * 5)
        points = [
            (x2, y2),
            (x2 - length * math.cos(angle - 0.45), y2 - length * math.sin(angle - 0.45)),
            (x2 - length * math.cos(angle + 0.45), y2 - length * math.sin(angle + 0.45)),
        ]
        draw.polygon(points, fill="red")
    elif tool == "text":
        if not text.strip():
            raise ValueError("Type or dictate the text." if language == "en" else "Escribe o dicta el texto.")
        try:
            font = ImageFont.truetype("arial.ttf", max(18, min(width, height) // 35))
        except OSError:
            font = ImageFont.load_default()
        draw.text((x1, y1), text, fill="red", font=font)
    else:
        raise ValueError(f"Unknown tool: {tool}" if language == "en" else f"Herramienta desconocida: {tool}")
    return result


class ImageEditor:
    def __init__(self, parent, image, voice_mode, on_save, on_close, language="es"):
        self.parent = parent
        self.image = image.copy()
        self.history = []
        self.voice_mode = voice_mode
        self.language = language
        self.on_save = on_save
        self.on_close = on_close
        self.start = None
        self.pending_text = None
        self.previous_grab = parent.grab_current()
        self.window = tk.Toplevel(parent)
        self.window.title(self.tr("Editor de capturas", "Capture editor"))
        self.window.protocol("WM_DELETE_WINDOW", self.cancel)
        self.tool = tk.StringVar(value="circle")
        self.status = tk.StringVar(value=self.tr("Selecciona una herramienta y arrastra sobre la imagen.",
                                                "Select a tool and drag over the image."))
        bar = ttk.Frame(self.window, padding=8)
        bar.pack(fill="x")
        for key, label in (ENGLISH_TOOLS if language == "en" else TOOLS).items():
            ttk.Radiobutton(bar, text=label, value=key, variable=self.tool,
                            command=self.clear_pending_text).pack(side="left", padx=3)
        ttk.Button(bar, text=self.tr("Deshacer", "Undo"), command=self.undo).pack(side="left", padx=4)
        self.canvas = tk.Canvas(self.window, highlightthickness=0, cursor="crosshair")
        self.canvas.pack(padx=10, pady=5)
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.move)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        ttk.Label(self.window, textvariable=self.status, wraplength=900).pack(padx=10, pady=5)
        buttons = ttk.Frame(self.window, padding=8)
        buttons.pack()
        ttk.Button(buttons, text=self.tr("Guardar edición", "Save edit"), command=self.save).pack(side="left", padx=5)
        ttk.Button(buttons, text=self.tr("Cancelar", "Cancel"), command=self.cancel).pack(side="left", padx=5)
        self.render()
        self.window.transient(parent)
        self.window.grab_set()

    def tr(self, spanish, english):
        return english if self.language == "en" else spanish

    def clear_pending_text(self):
        self.pending_text = None
        self.status.set(self.tr("Selecciona una zona de la imagen.", "Select an area of the image."))

    def render(self):
        shown = self.image.copy()
        shown.thumbnail((max(300, self.window.winfo_screenwidth() - 150),
                         max(200, self.window.winfo_screenheight() - 250)))
        self.scale_x = self.image.width / shown.width
        self.scale_y = self.image.height / shown.height
        self.photo = ImageTk.PhotoImage(shown, master=self.window)
        self.canvas.configure(width=shown.width, height=shown.height)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")

    def press(self, event):
        self.start = (event.x, event.y)

    def move(self, event):
        if self.start is None or self.tool.get() == "text":
            return
        self.canvas.delete("selection")
        self.canvas.create_rectangle(*self.start, event.x, event.y, outline="red", tags="selection")

    def release(self, event):
        if self.start is None:
            return
        start = (round(self.start[0] * self.scale_x), round(self.start[1] * self.scale_y))
        end = (round(event.x * self.scale_x), round(event.y * self.scale_y))
        self.start = None
        self.canvas.delete("selection")
        tool = self.tool.get()
        if tool == "text":
            if self.voice_mode:
                self.pending_text = start
                self.status.set(self.tr("Dicta el texto que deseas añadir.", "Dictate the text to add."))
                return
            text = simpledialog.askstring(self.tr("Texto", "Text"), self.tr("Texto de la anotación:", "Annotation text:"),
                                          parent=self.window)
            if text is None:
                return
        else:
            text = ""
        self.edit(tool, start, end, text)

    def edit(self, tool, start, end, text=""):
        try:
            result = apply_edit(self.image, tool, start, end, text, self.language)
        except ValueError as exc:
            messagebox.showerror(self.tr("Editor de capturas", "Capture editor"), str(exc), parent=self.window)
            return
        self.history.append(self.image)
        if len(self.history) > 5:
            self.history.pop(0)
        self.image = result
        self.render()
        self.status.set(self.tr("Edición aplicada. Puedes deshacer o guardar.", "Edit applied. Undo or save it."))

    def undo(self):
        if self.history:
            self.image = self.history.pop()
            self.render()
            self.status.set(self.tr("Última edición deshecha.", "Last edit undone."))

    def handle_voice(self, action, text):
        if not self.voice_mode:
            return
        if action and action.startswith("edit_"):
            command = action[5:]
            if command in TOOLS:
                self.tool.set(command)
                self.clear_pending_text()
            elif command == "undo":
                self.undo()
            elif command == "save":
                self.save()
            elif command == "cancel":
                self.cancel()
        elif action is None and self.pending_text is not None:
            position, self.pending_text = self.pending_text, None
            self.edit("text", position, position, text)

    def save(self):
        try:
            self.on_save(self.image)
        except (ValueError, OSError) as exc:
            messagebox.showerror(self.tr("Editor de capturas", "Capture editor"), str(exc), parent=self.window)
            return
        self._close()

    def cancel(self):
        self._close()

    def _close(self):
        self.window.destroy()
        if self.previous_grab and self.previous_grab.winfo_exists():
            self.previous_grab.grab_set()
        self.on_close()
