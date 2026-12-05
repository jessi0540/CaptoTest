"""Descarga los modelos de voz fijados para TestTrace."""
from pathlib import Path

from testtrace.voice import MODELS, ensure_voice_model

for language, (name, _) in MODELS.items():
    destination = Path(__file__).resolve().parent.parent / ".tools" / "voice-model" / name
    path = ensure_voice_model(print, destination=destination, language=language)
    print(f"Modelo local listo: {path}")
