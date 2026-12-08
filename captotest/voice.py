"""Reconocimiento local; nunca se guardan muestras de audio."""
import hashlib
import json
import math
import queue
import shutil
import sys
import tempfile
import threading
import urllib.request
import uuid
import zipfile
from array import array
from pathlib import Path

from .storage import resources, user_dir

MODEL_NAME = "vosk-model-small-es-0.42"
MODEL_URL = f"https://alphacephei.com/vosk/models/{MODEL_NAME}.zip"
MODEL_SHA256 = "09b239888f633ef2f0b4e09736e3d9936acfd810bc65d53fad45261762c6511f"
MODELS = {
    "es": (MODEL_NAME, MODEL_SHA256),
    "en": ("vosk-model-small-en-us-0.15",
           "30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498"),
}
_download_lock = threading.Lock()


class LowFrequencyFilter:
    """Reduce ruidos graves manteniendo el estado entre bloques de audio PCM."""

    def __init__(self, sample_rate=16000, cutoff=80):
        self.alpha = math.exp(-2 * math.pi * cutoff / sample_rate)
        self.previous_input = 0.0
        self.previous_output = 0.0

    def process(self, chunk):
        samples = array("h")
        samples.frombytes(chunk)
        if sys.byteorder != "little":
            samples.byteswap()
        for index, sample in enumerate(samples):
            output = self.alpha * (self.previous_output + sample - self.previous_input)
            self.previous_input = sample
            self.previous_output = output
            samples[index] = max(-32768, min(32767, round(output)))
        if sys.byteorder != "little":
            samples.byteswap()
        return samples.tobytes()


def _is_model(path):
    return (path / "am" / "final.mdl").is_file() and (path / "conf" / "model.conf").is_file()


def bundled_model_path(language="es"):
    if language not in MODELS:
        raise ValueError(f"Idioma de voz no válido: {language}")
    model_name = MODELS[language][0]
    root = resources()
    candidates = (
        root / "models" / model_name,
        root / ".tools" / "voice-model" / model_name,
    )
    return next((path for path in candidates if _is_model(path)), None)


def ensure_voice_model(on_progress=None, destination=None, language="es"):
    if language not in MODELS:
        raise ValueError(f"Idioma de voz no válido: {language}")
    model_name, model_sha256 = MODELS[language]
    bundled = bundled_model_path(language)
    if bundled:
        return bundled

    destination = Path(destination) if destination else user_dir() / "models" / model_name
    if _is_model(destination):
        return destination

    destination.parent.mkdir(parents=True, exist_ok=True)
    with _download_lock:
        if _is_model(destination):
            return destination
        archive = destination.parent / f"{model_name}.zip.part"
        extraction = destination.parent / f".{model_name}-{uuid.uuid4().hex}.tmp"
        try:
            request = urllib.request.Request(
                f"https://alphacephei.com/vosk/models/{model_name}.zip", headers={"User-Agent": "CaptoTest"}
            )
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
                        message = "Downloading the voice model" if language == "en" else "Descargando el modelo de voz"
                        on_progress(f"{message}{percent}...")

            checksum = hashlib.sha256()
            with archive.open("rb") as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    checksum.update(chunk)
            digest = checksum.hexdigest()
            if digest != model_sha256:
                raise ValueError("La descarga del modelo de voz no coincide con su checksum SHA-256.")

            extraction.mkdir()
            with zipfile.ZipFile(archive) as package:
                for member in package.infolist():
                    relative = Path(member.filename)
                    if relative.is_absolute() or ".." in relative.parts:
                        raise ValueError("El archivo del modelo contiene una ruta no válida.")
                    package.extract(member, extraction)

            extracted = extraction / model_name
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
    def __init__(self, model_path, on_text, on_error, on_status=None, language="es"):
        if language not in MODELS:
            raise ValueError(f"Idioma de voz no válido: {language}")
        self.language = language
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
                self.on_status("The configured folder has no valid model; using the default model."
                               if self.language == "en" else
                               "La carpeta configurada no contiene un modelo válido; usaré el modelo predeterminado.")
                model_path = None
            model_path = model_path or bundled_model_path(self.language)
            if not model_path:
                self.on_status("Preparing the voice model automatically..." if self.language == "en"
                               else "Preparando el modelo de voz automáticamente...")
                model_path = ensure_voice_model(self.on_status, language=self.language)
            self.on_status("Loading voice model..." if self.language == "en" else "Cargando modelo de voz...")
            model = Model(str(model_path))
            samples = queue.Queue(maxsize=20)
            self.on_status("Listening" if self.language == "en" else "Escuchando")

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
            audio_filter = LowFrequencyFilter()
            with sd.RawInputStream(samplerate=16000, blocksize=1600, dtype="int16",
                                   channels=1, callback=callback):
                while not self.stop_event.is_set():
                    try:
                        chunk = samples.get(timeout=0.25)
                    except queue.Empty:
                        continue
                    if recognizer.AcceptWaveform(audio_filter.process(chunk)):
                        text = json.loads(recognizer.Result()).get("text", "").strip()
                        if text:
                            self.on_text(text)
        except Exception as exc:
            message = "Could not use the microphone or model" if self.language == "en" else (
                "No se pudo usar el micrófono o el modelo"
            )
            self.on_error(f"{message}: {exc}")


def action_for(text, aliases):
    phrase = text.strip().casefold()
    for action, phrases in aliases.items():
        if phrase in (p.strip().casefold() for p in phrases):
            return action
    return None
