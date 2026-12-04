"""Reconocimiento local; nunca se guardan muestras de audio."""
import hashlib
import json
import queue
import shutil
import tempfile
import threading
import urllib.request
import uuid
import zipfile
from pathlib import Path

from .storage import resources, user_dir

MODEL_NAME = "vosk-model-small-es-0.42"
MODEL_URL = f"https://alphacephei.com/vosk/models/{MODEL_NAME}.zip"
MODEL_SHA256 = "09b239888f633ef2f0b4e09736e3d9936acfd810bc65d53fad45261762c6511f"
_download_lock = threading.Lock()


def _is_model(path):
    return (path / "am" / "final.mdl").is_file() and (path / "conf" / "model.conf").is_file()


def bundled_model_path():
    root = resources()
    candidates = (
        root / "models" / MODEL_NAME,
        root / ".tools" / "voice-model" / MODEL_NAME,
    )
    return next((path for path in candidates if _is_model(path)), None)


def ensure_voice_model(on_progress=None, destination=None):
    bundled = bundled_model_path()
    if bundled:
        return bundled

    destination = Path(destination) if destination else user_dir() / "models" / MODEL_NAME
    if _is_model(destination):
        return destination

    destination.parent.mkdir(parents=True, exist_ok=True)
    with _download_lock:
        if _is_model(destination):
            return destination
        archive = destination.parent / f"{MODEL_NAME}.zip.part"
        extraction = destination.parent / f".{MODEL_NAME}-{uuid.uuid4().hex}.tmp"
        try:
            request = urllib.request.Request(MODEL_URL, headers={"User-Agent": "TestTrace"})
            with urllib.request.urlopen(request, timeout=30) as response, archive.open("wb") as output:
                total = int(response.headers.get("Content-Length", "0"))
                downloaded = 0
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
                    downloaded += len(chunk)
                    if on_progress:
                        percent = f" ({downloaded * 100 // total}%)" if total else ""
                        on_progress(f"Descargando el modelo de voz{percent}...")

            checksum = hashlib.sha256()
            with archive.open("rb") as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    checksum.update(chunk)
            digest = checksum.hexdigest()
            if digest != MODEL_SHA256:
                raise ValueError("La descarga del modelo de voz no coincide con su checksum SHA-256.")

            extraction.mkdir()
            with zipfile.ZipFile(archive) as package:
                for member in package.infolist():
                    relative = Path(member.filename)
                    if relative.is_absolute() or ".." in relative.parts:
                        raise ValueError("El archivo del modelo contiene una ruta no válida.")
                    package.extract(member, extraction)

            extracted = extraction / MODEL_NAME
            if not _is_model(extracted):
                raise ValueError("El paquete descargado no contiene un modelo Vosk válido.")
            if destination.exists():
                shutil.rmtree(destination)
            extracted.replace(destination)
            return destination
        except Exception:
            if extraction.exists():
                shutil.rmtree(extraction)
            raise
        finally:
            archive.unlink(missing_ok=True)


class Voice:
    def __init__(self, model_path, on_text, on_error, on_status=None):
        self.model_path = Path(model_path).expanduser() if model_path else None
        self.on_text = on_text
        self.on_error = on_error
        self.on_status = on_status or (lambda message: None)
        self.stop_event = threading.Event()
        self.thread = None

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()

    def _run(self):
        try:
            import sounddevice as sd
            from vosk import KaldiRecognizer, Model

            model_path = self.model_path
            if model_path and not _is_model(model_path):
                self.on_status("La carpeta configurada no contiene un modelo válido; usaré el modelo predeterminado.")
                model_path = None
            model_path = model_path or bundled_model_path()
            if not model_path:
                self.on_status("Preparando el modelo de voz automáticamente...")
                model_path = ensure_voice_model(self.on_status)
            self.on_status("Cargando modelo de voz...")
            model = Model(str(model_path))
            samples = queue.Queue(maxsize=8)
            self.on_status("Micrófono: escuchando")

            def callback(indata, frames, time_info, status):
                if status:
                    self.on_error(str(status))
                try:
                    samples.put_nowait(bytes(indata))
                except queue.Full:
                    try:
                        samples.get_nowait()
                    except queue.Empty:
                        pass
                    samples.put_nowait(bytes(indata))

            recognizer = KaldiRecognizer(model, 16000)
            with sd.RawInputStream(samplerate=16000, blocksize=4000, dtype="int16",
                                   channels=1, callback=callback):
                while not self.stop_event.is_set():
                    try:
                        chunk = samples.get(timeout=0.25)
                    except queue.Empty:
                        continue
                    if recognizer.AcceptWaveform(chunk):
                        text = json.loads(recognizer.Result()).get("text", "").strip()
                        if text:
                            self.on_text(text)
        except Exception as exc:
            self.on_error(f"No se pudo usar el micrófono o el modelo: {exc}")


def action_for(text, aliases):
    phrase = text.strip().casefold()
    for action, phrases in aliases.items():
        if phrase in (p.strip().casefold() for p in phrases):
            return action
    return None
