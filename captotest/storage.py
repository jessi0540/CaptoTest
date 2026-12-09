"""Persistencia local compartida por GUI y CLI."""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import uuid
import warnings
from datetime import datetime
from pathlib import Path, PureWindowsPath
from tempfile import NamedTemporaryFile
from typing import Any

from filelock import FileLock

from .config_translation import SPANISH_KEYS, LEGACY_FOOTER, decode_config, encode_config
from .i18n import LocalizedValueError

VOICE_ACTIONS = (
    "start", "case", "defect", "save_name", "capture", "finding", "pause", "resume",
    "finish", "save_description", "skip_description",
    "edit_circle", "edit_rectangle", "edit_arrow", "edit_text", "edit_crop", "edit_blur",
    "edit_undo", "edit_save", "edit_cancel",
)
VOICE_ALIASES_VERSION = 3
CONTEXTUAL_ALIAS_ACTIONS = frozenset(("save_name", "save_description"))
DEFAULT_FOLDER_PATTERN = "{name}_{date}_{time}"
OLD_FOLDER_PATTERN = "{date}_{name}_{number}"


def resources() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))


def user_dir() -> Path:
    root = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
    current = root / "CaptoTest"
    legacy = root / "TestTrace"
    if legacy.exists() and not current.exists():
        return legacy
    if legacy.exists() and current.exists():
        raise LocalizedValueError(
            f"Existen dos carpetas de configuración: {current} y {legacy}. "
            "Cierra las aplicaciones y resuelve el conflicto antes de continuar; no se ha sobrescrito ningún archivo.",
            f"Two configuration folders exist: {current} and {legacy}. "
            "Close the applications and resolve the conflict before continuing; no files were overwritten.",
        )
    return current


def documents_dir() -> Path:
    if sys.platform == "win32":
        import ctypes

        path = ctypes.create_unicode_buffer(260)
        result = ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, path)
        if result == 0 and path.value:
            return Path(path.value)
    return Path.home() / "Documents"


def default_evidence_dir() -> Path:
    legacy = documents_dir() / "TestTrace" / "Evidencias"
    return legacy if legacy.exists() else documents_dir() / "CaptoTest" / "Evidencias"


def default_screenshots_dir() -> Path:
    legacy = documents_dir() / "TestTrace" / "Capturas"
    return legacy if legacy.exists() else documents_dir() / "CaptoTest" / "Capturas"


def png_name(name: str) -> str:
    name = name.strip()
    stem = name[:-4] if name.lower().endswith(".png") else name
    if (not stem or stem.endswith((" ", ".")) or PureWindowsPath(stem).is_reserved()
            or re.search(r'[<>:"/\\|?*\x00-\x1f]', stem)):
        raise LocalizedValueError("Escribe un nombre de archivo válido, sin rutas.",
                                  "Enter a valid file name without a folder path.")
    return stem + ".png"


def save_screenshot(image, target: Path, *, unique=False, overwrite=False) -> Path:
    """Publish a complete PNG only after encoding succeeds."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        image.save(temporary, format="PNG")
        if overwrite:
            return temporary.replace(target)
        candidate = target
        number = 1
        while True:
            try:
                if os.name == "nt":
                    temporary.rename(candidate)
                else:
                    os.link(temporary, candidate)
                return candidate
            except FileExistsError:
                if not unique:
                    raise
                number += 1
                candidate = target.with_name(f"{target.stem}_{number:02d}.png")
    finally:
        temporary.unlink(missing_ok=True)


def resolve_legacy_path(path: Path) -> Path:
    local = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
    for root in (local, documents_dir()):
        legacy = root / "TestTrace"
        current = root / "CaptoTest"
        if legacy.exists() or not current.exists():
            continue
        try:
            relative = path.relative_to(legacy)
        except ValueError:
            continue
        return current / relative
    return path


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, path)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def config() -> dict:
    path = user_dir() / "config.json"
    defaults = read_json(resources() / "config.example.json")
    if not path.exists():
        return defaults
    try:
        stored = read_json(path)
    except (OSError, json.JSONDecodeError) as exc:
        return _recover_config(path, defaults, exc)
    if not isinstance(stored, dict):
        return _recover_config(path, defaults, ValueError("debe contener un objeto JSON"))
    try:
        migrated = _merge_config(decode_config(stored), defaults)
        validate_config(migrated)
    except ValueError as exc:
        return _recover_config(path, defaults, exc)
    if encode_config(migrated) != stored:
        mixed = any(canonical != translated and canonical in stored and translated in stored
                    for canonical, translated in SPANISH_KEYS.items())
        backup = None
        if mixed:
            backup = _backup_path(path, "mixed")
            shutil.copy2(path, backup)
        save_config(migrated)
        if backup:
            warnings.warn(f"Se reconciliaron claves duplicadas compatibles; copia original: {backup}.",
                          RuntimeWarning, stacklevel=2)
    return migrated


def _merge_config(stored: dict, defaults: dict) -> dict:
    version = stored.get("voice_aliases_version", 1)
    if not isinstance(version, int) or isinstance(version, bool) or version > VOICE_ALIASES_VERSION:
        raise ValueError(f"Versión de comandos de voz no válida: {version}.")
    merged = {**defaults, **stored}
    if stored.get("folder_pattern") == OLD_FOLDER_PATTERN:
        merged["folder_pattern"] = DEFAULT_FOLDER_PATTERN
    if stored.get("report_footer") == LEGACY_FOOTER:
        merged["report_footer"] = defaults["report_footer"]
    if stored.get("report_header") == "TestTrace | {title} | {name}":
        merged["report_header"] = defaults["report_header"]
    stored_aliases = stored.get("aliases")
    if not isinstance(stored_aliases, dict):
        stored_aliases = {}
    aliases = {**defaults["aliases"], **stored_aliases}
    if version < 2:
        for action in VOICE_ACTIONS:
            phrases = list(defaults["aliases"].get(action, []))
            stored_phrases = stored_aliases.get(action, [])
            if not isinstance(stored_phrases, list):
                aliases[action] = stored_phrases
                continue
            phrases.extend(stored_phrases)
            unique = {}
            for phrase in phrases:
                if isinstance(phrase, str):
                    unique.setdefault(phrase.strip().casefold(), phrase)
            aliases[action] = list(unique.values())
    merged["aliases"] = aliases
    merged["voice_aliases_version"] = VOICE_ALIASES_VERSION
    for key in ("evidence_dir", "screenshots_dir", "report_footer_image"):
        if isinstance(merged.get(key), str) and merged[key]:
            path = Path(merged[key]).expanduser()
            remapped = resolve_legacy_path(path)
            if remapped != path:
                merged[key] = str(remapped)
    return merged


def _backup_path(path: Path, label: str) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    return path.with_name(f"{path.stem}.{label}-{timestamp}-{uuid.uuid4().hex[:8]}{path.suffix}")


def _recover_config(path: Path, defaults: dict, error: Exception) -> dict:
    backup = _backup_path(path, "invalid")
    shutil.copy2(path, backup)
    last_good = user_dir() / "config.last-good.json"
    if last_good.is_file():
        try:
            recovered = read_json(last_good)
            if not isinstance(recovered, dict):
                raise ValueError("la copia debe contener un objeto JSON")
            recovered = _merge_config(decode_config(recovered), defaults)
            validate_config(recovered)
        except (OSError, json.JSONDecodeError, ValueError) as recovery_error:
            raise ValueError(
                f"La configuración {path} es inválida ({error}) y la copia {last_good} "
                f"tampoco es válida ({recovery_error}). Se conservó el archivo dañado en {backup}."
            ) from recovery_error
        write_json(path, encode_config(recovered))
        warnings.warn(
            f"Se restauró {path} desde {last_good}; el archivo anterior se conservó en {backup}.",
            RuntimeWarning,
            stacklevel=2,
        )
        return recovered
    raise ValueError(
        f"La configuración {path} es inválida ({error}) y no existe una copia válida. "
        f"Se conservó el archivo dañado en {backup}."
    ) from error


def _render_folder_name(pattern: str, date: str, time: str, name: str, number: str) -> str:
    try:
        folder_name = pattern.format(date=date, time=time, name=name, number=number)
    except (KeyError, ValueError, IndexError, AttributeError) as exc:
        raise ValueError("El formato de carpeta solo admite {date}, {time}, {name} y {number}.") from exc
    if (not folder_name or folder_name in (".", "..") or Path(folder_name).name != folder_name
            or re.search(r'[<>:"/\\|?*\x00-\x1f]', folder_name)
            or folder_name.endswith((" ", "."))):
        raise ValueError("El formato de carpeta debe generar un nombre sencillo, sin rutas.")
    return folder_name


def validate_config(value: dict) -> None:
    if not isinstance(value, dict):
        raise ValueError("La configuración debe ser un objeto JSON.")
    if value.get("mode") not in ("guided", "meeting"):
        raise ValueError("El modo debe ser guided o meeting.")
    if not isinstance(value.get("monitor"), int) or value["monitor"] < 1:
        raise ValueError("El monitor debe ser un número entero positivo.")
    for key in ("evidence_dir", "screenshots_dir", "folder_pattern", "report_footer_image"):
        if not isinstance(value.get(key, ""), str):
            raise ValueError(f"{key} debe ser texto.")
    if value.get("language", "es") not in ("es", "en"):
        raise ValueError("El idioma debe ser es o en.")
    if value.get("report_theme", "auto") not in ("auto", "light", "dark"):
        raise ValueError("El tema del reporte debe ser auto, light o dark.")
    if value.get("ui_theme", "auto") not in ("auto", "light", "dark"):
        raise ValueError("El tema de la interfaz debe ser auto, light o dark.")
    if not isinstance(value.get("capture_descriptions", True), bool):
        raise ValueError("La opción de descripciones debe ser verdadera o falsa.")
    if value.get("capture_edit_mode", "none") not in ("none", "manual", "voice"):
        raise ValueError("El modo de edición debe ser none, manual o voice.")
    if value.get("screenshot_save_mode", "review") not in ("review", "quick"):
        raise ValueError("El guardado de capturas debe ser review o quick.")
    for key in ("include_cursor", "highlight_clicks"):
        if not isinstance(value.get(key, False), bool):
            raise ValueError(f"{key} debe ser verdadero o falso.")
    if not isinstance(value.get("voice_tips", True), bool):
        raise ValueError("voice_tips debe ser verdadero o falso.")
    pattern = value.get("folder_pattern", DEFAULT_FOLDER_PATTERN)
    if not pattern.strip():
        raise ValueError("El formato del nombre de carpeta no puede estar vacío.")
    _render_folder_name(pattern, "2024-01-01", "12-34-56", "ejecucion", "01")
    _validate_aliases(value.get("aliases"))
    banks = value.get("aliases_by_language", {})
    if not isinstance(banks, dict) or set(banks) - {"es", "en"}:
        raise ValueError("Los comandos por idioma deben usar únicamente es y en.")
    for aliases in banks.values():
        _validate_aliases(aliases)


def _validate_aliases(aliases) -> None:
    if not isinstance(aliases, dict):
        raise ValueError("Falta el catálogo de alias.")
    unknown_actions = set(aliases) - set(VOICE_ACTIONS)
    if unknown_actions:
        raise ValueError(f"Comandos de voz desconocidos: {', '.join(sorted(unknown_actions))}.")
    seen = {}
    for action in VOICE_ACTIONS:
        phrases = aliases.get(action)
        if not isinstance(phrases, list) or not phrases:
            raise ValueError(f"Indica al menos una frase para {action}.")
        for phrase in phrases:
            if not isinstance(phrase, str) or not phrase.strip():
                raise ValueError(f"Frase vacía en {action}.")
            key = phrase.strip().casefold()
            if key in seen and seen[key] != action:
                if {seen[key], action} != CONTEXTUAL_ALIAS_ACTIONS:
                    raise ValueError(f"Frase '{phrase}' compartida por {seen[key]} y {action}.")
            seen[key] = action


def save_config(value: dict) -> None:
    value = {**decode_config(value), "voice_aliases_version": VOICE_ALIASES_VERSION}
    if isinstance(value.get("aliases_by_language"), dict):
        banks = {**value["aliases_by_language"], value.get("language", "es"): value.get("aliases")}
        value["aliases_by_language"] = banks
    validate_config(value)
    path = user_dir() / "config.json"
    if path.exists():
        try:
            old = read_json(path)
        except json.JSONDecodeError:
            backup = _backup_path(path, "invalid")
            shutil.copy2(path, backup)
        else:
            if isinstance(old, dict):
                try:
                    defaults = read_json(resources() / "config.example.json")
                    merged_old = _merge_config(decode_config(old), defaults)
                    validate_config(merged_old)
                except ValueError:
                    backup = _backup_path(path, "invalid")
                    shutil.copy2(path, backup)
                else:
                    write_json(user_dir() / "config.last-good.json", old)
    write_json(path, encode_config(value))
    write_json(user_dir() / "config.last-good.json", encode_config(value))


def safe_filename(value: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", value).strip(" .")
    name = name[:100].rstrip(" .") or "ejecucion"
    if re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", name):
        name = f"_{name}"
    return name


def _create_session_folder(root: Path, name: str, pattern: str) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().astimezone()
    date = timestamp.strftime("%Y-%m-%d")
    time = timestamp.strftime("%H-%M-%S")
    name = safe_filename(name)
    first_name = None
    for number in range(1, 10000):
        folder_name = _render_folder_name(pattern, date, time, name, f"{number:02d}")
        if first_name is None:
            first_name = folder_name
        elif folder_name == first_name:
            folder_name = f"{folder_name}_{number:02d}"
        folder = root / folder_name
        try:
            folder.mkdir(exist_ok=False)
            return folder
        except FileExistsError:
            continue
    raise FileExistsError(f"No se pudo crear una carpeta única dentro de {root}.")


class Store:
    def __init__(self, base: Path | None = None):
        self.base = base or user_dir()
        self.base.mkdir(parents=True, exist_ok=True)
        self.lock = FileLock(str(self.base / "state.lock"), timeout=15)
        self.state_path = self.base / "state.json"

    def _state(self) -> dict:
        return read_json(self.state_path) if self.state_path.exists() else {"active": None, "sessions": {}}

    def _load(self, state: dict, session_id: str) -> tuple[Path, dict]:
        if session_id not in state["sessions"]:
            raise LocalizedValueError(f"No se encontró la ejecución {session_id}.", f"Run not found: {session_id}.")
        folder = resolve_legacy_path(Path(state["sessions"][session_id]))
        return folder, read_json(folder / "session.json")

    def _active(self, state: dict) -> tuple[Path, dict] | None:
        if not state["active"]:
            return None
        folder, session = self._load(state, state["active"])
        # finish() persists the manifest before clearing the index. Repair under the same lock.
        if session.get("id") == state["active"] and session.get("finished_at") and session.get("result"):
            state["active"] = None
            write_json(self.state_path, state)
            return None
        return folder, session

    def _require_active(self, state: dict) -> tuple[Path, dict]:
        current = self._active(state)
        if current is None:
            raise LocalizedValueError("No hay una ejecución activa.", "There is no active run.")
        return current

    def start(self, kind: str, name: str, profile: dict) -> dict:
        if kind not in ("case", "defect", "document") or not name.strip():
            raise LocalizedValueError("Indica el tipo y el nombre de la ejecución.", "Enter a run type and name.")
        with self.lock:
            state = self._state()
            if self._active(state) is not None:
                raise LocalizedValueError("Ya existe una ejecución activa.", "A run is already active.")
            session_id = str(uuid.uuid4())
            root = Path(profile.get("evidence_dir") or default_evidence_dir()).expanduser()
            folder = _create_session_folder(
                root, name.strip(), profile.get("folder_pattern", DEFAULT_FOLDER_PATTERN)
            )
            session = {
                "schema_version": 1, "id": session_id, "type": kind, "name": name.strip(),
                "started_at": now(), "finished_at": None, "result": None,
                "profile": profile, "captures": [], "findings": [], "linked_defects": [], "exports": {},
                "paused": False,
            }
            write_json(folder / "session.json", session)
            state["sessions"][session_id] = str(folder.resolve())
            state["active"] = session_id
            write_json(self.state_path, state)
            return session

    def get(self, session_id: str | None = None) -> tuple[Path, dict]:
        with self.lock:
            state = self._state()
            return self._load(state, session_id) if session_id else self._require_active(state)

    def recent(self, limit=5):
        with self.lock:
            state = self._state()
            runs = []
            for session_id in reversed(state["sessions"]):
                try:
                    folder, session = self._load(state, session_id)
                    if session.get("finished_at") and session.get("id") == session_id:
                        runs.append((folder, session))
                except (OSError, ValueError):
                    continue
                if len(runs) >= limit:
                    break
            return runs

    def active(self) -> dict | None:
        with self.lock:
            current = self._active(self._state())
            return current[1] if current else None

    def pause(self) -> dict:
        with self.lock:
            folder, session = self._require_active(self._state())
            session["paused"] = True
            write_json(folder / "session.json", session)
            return session

    def resume(self) -> dict:
        with self.lock:
            folder, session = self._require_active(self._state())
            session["paused"] = False
            write_json(folder / "session.json", session)
            return session

    def capture(self, description: str = "", finding: bool = False, event_id: str | None = None,
                grabber=None) -> dict:
        with self.lock:
            folder, session = self._require_active(self._state())
            if session.get("paused"):
                raise LocalizedValueError("La ejecución está pausada. Di «reanudar» para continuar.",
                                          "The run is paused. Resume it to continue.")
            if event_id:
                for existing in session["captures"]:
                    if existing.get("event_id") == event_id:
                        return existing
            capture_id = str(uuid.uuid4())
            relative = f"captures/{capture_id}.png"
            target = folder / relative
            target.parent.mkdir(exist_ok=True)
            if grabber is None:
                if session["profile"].get("highlight_clicks", False):
                    raise LocalizedValueError("El resaltado del último clic requiere la interfaz gráfica.",
                                              "Click highlighting requires the graphical interface.")
                if session["profile"].get("include_cursor", False):
                    capture_screen(target, session["profile"]["monitor"], include_cursor=True)
                else:
                    capture_screen(target, session["profile"]["monitor"])
            else:
                grabber(target, session["profile"]["monitor"])
            item = {"id": capture_id, "file": relative, "time": now(),
                    "description": description, "event_id": event_id}
            if finding:
                previous = session["captures"][-1]["id"] if session["captures"] else None
                session["findings"].append({"id": str(uuid.uuid4()), "capture_id": capture_id,
                                            "previous_capture_id": previous, "description": description})
            session["captures"].append(item)
            write_json(folder / "session.json", session)
            return item

    def describe(self, capture_id: str, description: str) -> None:
        with self.lock:
            folder, session = self._require_active(self._state())
            item = next((c for c in session["captures"] if c["id"] == capture_id), None)
            if item is None:
                raise ValueError("No se encontró la captura.")
            item["description"] = description
            write_json(folder / "session.json", session)

    def set_capture_descriptions(self, enabled: bool) -> None:
        if not isinstance(enabled, bool):
            raise ValueError("La opción de descripciones debe ser verdadera o falsa.")
        with self.lock:
            folder, session = self._require_active(self._state())
            session["profile"]["capture_descriptions"] = enabled
            write_json(folder / "session.json", session)

    def edit_capture(self, capture_id: str, image) -> None:
        with self.lock:
            folder, session = self._require_active(self._state())
            item = next((capture for capture in session["captures"] if capture["id"] == capture_id), None)
            if item is None:
                raise ValueError("No se encontró la captura.")
            relative = f"captures/{capture_id}-edited-{uuid.uuid4().hex}.png"
            target = folder / relative
            try:
                image.save(target, format="PNG")
                item["file"] = relative
                write_json(folder / "session.json", session)
            except (OSError, ValueError):
                target.unlink(missing_ok=True)
                raise

    def create_defect(self, finding_id: str, capture_ids: list[str], title: str,
                      expected: str, actual: str, severity: str, priority: str, criticality: str = "") -> dict:
        if not title.strip() or not capture_ids:
            raise ValueError("Indica un título y selecciona al menos una captura.")
        with self.lock:
            state = self._state()
            source_folder, source = self._require_active(state)
            if source["type"] != "case":
                raise ValueError("Solo se pueden vincular hallazgos de un caso.")
            finding = next((f for f in source["findings"] if f["id"] == finding_id), None)
            if finding is None:
                raise ValueError("No se encontró el hallazgo.")
            captures = {c["id"]: c for c in source["captures"]}
            if any(capture_id not in captures for capture_id in capture_ids):
                raise ValueError("Una de las capturas seleccionadas no existe.")
            defect_id = str(uuid.uuid4())
            folder = _create_session_folder(
                source_folder.parent, title.strip(), source["profile"].get(
                    "folder_pattern", DEFAULT_FOLDER_PATTERN
                )
            )
            (folder / "captures").mkdir(exist_ok=False)
            copied = []
            for capture_id in dict.fromkeys(capture_ids):
                original = captures[capture_id]
                new_id = str(uuid.uuid4())
                relative = f"captures/{new_id}.png"
                shutil.copyfile(source_folder / original["file"], folder / relative)
                copied.append({**original, "id": new_id, "file": relative,
                               "source_capture_id": capture_id, "event_id": None})
            defect = {
                "schema_version": 1, "id": defect_id, "type": "defect", "name": title.strip(),
                "started_at": now(), "finished_at": now(), "result": "Abierto",
                "profile": source["profile"], "captures": copied, "findings": [], "linked_defects": [],
                "exports": {}, "origin": {"session_id": source["id"], "finding_id": finding_id},
                "expected": expected, "actual": actual, "severity": severity, "priority": priority,
                "criticality": criticality,
            }
            write_json(folder / "session.json", defect)
            source.setdefault("linked_defects", []).append(defect_id)
            write_json(source_folder / "session.json", source)
            state["sessions"][defect_id] = str(folder.resolve())
            write_json(self.state_path, state)
            return defect

    def create_from_images(self, kind: str, name: str, profile: dict, paths: list[Path]) -> tuple[Path, dict]:
        if kind not in ("case", "defect", "document") or not name.strip() or not paths:
            raise ValueError("Indica el tipo, el nombre y al menos una captura.")
        from PIL import Image

        sources = [Path(path) for path in paths]
        for path in sources:
            with Image.open(path) as image:
                if image.format != "PNG":
                    raise ValueError(f"La captura no es un PNG válido: {path.name}")
                image.verify()
        with self.lock:
            state = self._state()
            root = Path(profile.get("evidence_dir") or default_evidence_dir()).expanduser()
            folder = _create_session_folder(root, name.strip(), profile.get("folder_pattern", DEFAULT_FOLDER_PATTERN))
            try:
                captures_dir = folder / "captures"
                captures_dir.mkdir()
                captures = []
                for path in sources:
                    capture_id = str(uuid.uuid4())
                    relative = f"captures/{capture_id}.png"
                    shutil.copyfile(path, folder / relative)
                    capture_time = datetime.fromtimestamp(path.stat().st_mtime).astimezone().isoformat(timespec="seconds")
                    captures.append({"id": capture_id, "file": relative, "time": capture_time,
                                     "description": "", "event_id": None})
                timestamp = now()
                session = {
                    "schema_version": 1, "id": str(uuid.uuid4()), "type": kind, "name": name.strip(),
                    "started_at": timestamp, "finished_at": timestamp,
                    "result": {"case": "Pendiente", "defect": "Abierto", "document": "No aplica"}[kind],
                    "profile": profile, "captures": captures, "findings": [], "linked_defects": [],
                    "exports": {}, "paused": False,
                }
                write_json(folder / "session.json", session)
                state["sessions"][session["id"]] = str(folder.resolve())
                write_json(self.state_path, state)
            except OSError as exc:
                raise OSError(f"No se pudo crear el documento. La carpeta parcial quedó en {folder}: {exc}") from exc
            return folder, session

    def finish(self, result: str) -> tuple[Path, dict]:
        if not result.strip():
            raise LocalizedValueError("Selecciona un resultado o estado.", "Select a result or status.")
        with self.lock:
            state = self._state()
            folder, session = self._require_active(state)
            session["result"] = result
            session["finished_at"] = now()
            session["paused"] = False
            write_json(folder / "session.json", session)
            state["active"] = None
            write_json(self.state_path, state)
            return folder, session


def capture_screen(target: Path, monitor: int, *, include_cursor: bool = False,
                   click_position: tuple[int, int] | None = None) -> None:
    import mss
    from mss.exception import ScreenShotError

    try:
        with mss.mss() as screen:
            if monitor < 1 or monitor >= len(screen.monitors):
                raise LocalizedValueError(f"Monitor {monitor} no disponible.", f"Monitor {monitor} is unavailable.")
            if not include_cursor and click_position is None:
                screen.shot(mon=monitor, output=str(target))
                return
            from PIL import Image, ImageDraw

            bounds = screen.monitors[monitor]
            shot = screen.grab(bounds)
            image = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
            if include_cursor:
                from .windows_capture import draw_cursor
                image = draw_cursor(image, bounds)
            if click_position is not None:
                x, y = click_position[0] - bounds["left"], click_position[1] - bounds["top"]
                if 0 <= x < image.width and 0 <= y < image.height:
                    radius = max(12, min(image.size) // 100)
                    ImageDraw.Draw(image).ellipse((x - radius, y - radius, x + radius, y + radius),
                                                  outline="red", width=max(3, radius // 5))
            image.save(target, format="PNG")
    except ScreenShotError as exc:
        raise RuntimeError(f"No se pudo capturar el monitor: {exc}") from exc
