"""Descarga el modelo español fijado para TestTrace."""
from pathlib import Path

from testtrace.voice import ensure_voice_model

destination = Path(__file__).resolve().parent.parent / ".tools" / "voice-model" / "vosk-model-small-es-0.42"
path = ensure_voice_model(lambda message: print(message), destination=destination)
print(f"Modelo local listo: {path}")
