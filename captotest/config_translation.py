"""Traducción del archivo de configuración sin modificar datos del usuario."""
from copy import deepcopy


SPANISH_KEYS = {
    "project": "proyecto", "system": "sistema", "module": "modulo",
    "environment": "ambiente", "build": "compilacion", "executor": "ejecutor",
    "role": "rol", "mode": "modo", "monitor": "monitor",
    "evidence_dir": "carpeta_evidencias", "screenshots_dir": "carpeta_capturas",
    "screenshot_save_mode": "guardado_capturas",
    "folder_pattern": "patron_carpeta", "report_header": "encabezado_reporte",
    "report_footer": "pie_reporte", "report_footer_image": "imagen_pie_reporte",
    "report_theme": "tema_reporte", "ui_theme": "tema_interfaz", "language": "idioma",
    "capture_descriptions": "descripciones_captura", "capture_edit_mode": "modo_edicion_captura",
    "include_cursor": "incluir_cursor", "highlight_clicks": "resaltar_clics",
    "voice_aliases_version": "version_alias_voz", "voice_model": "modelo_voz",
    "voice_tips": "consejos_voz",
    "aliases": "comandos", "aliases_by_language": "comandos_por_idioma",
}

SPANISH_ACTIONS = {
    "start": "iniciar_ejecucion", "case": "caso_prueba", "defect": "defecto",
    "save_name": "guardar_ejecucion", "capture": "captura", "finding": "hallazgo",
    "pause": "pausar", "resume": "reanudar", "finish": "finalizar",
    "save_description": "guardar_descripcion", "skip_description": "omitir_descripcion",
    "edit_circle": "editor_circulo", "edit_rectangle": "editor_rectangulo",
    "edit_arrow": "editor_flecha", "edit_text": "editor_texto",
    "edit_crop": "editor_recortar", "edit_blur": "editor_desenfocar",
    "edit_undo": "editor_deshacer", "edit_save": "editor_guardar",
    "edit_cancel": "editor_cancelar",
}

SPANISH_VALUES = {
    "screenshot_save_mode": {"review": "revisar", "quick": "rapido"},
    "mode": {"guided": "guiado", "meeting": "reunion"},
    "report_theme": {"auto": "automatico", "light": "claro", "dark": "oscuro"},
    "ui_theme": {"auto": "automatico", "light": "claro", "dark": "oscuro"},
    "capture_edit_mode": {"none": "ninguno", "manual": "manual", "voice": "voz"},
}

ENGLISH_ALIASES = {
    "start": ["start run"], "case": ["test case"], "defect": ["create defect", "defect"],
    "save_name": ["save run", "save"], "capture": ["capture", "take screenshot"],
    "finding": ["mark finding"], "pause": ["pause"], "resume": ["resume"],
    "finish": ["finish"], "save_description": ["save description", "save"],
    "skip_description": ["skip description"], "edit_circle": ["editor circle"],
    "edit_rectangle": ["editor rectangle"], "edit_arrow": ["editor arrow"],
    "edit_text": ["editor text"], "edit_crop": ["editor crop"],
    "edit_blur": ["editor blur"], "edit_undo": ["editor undo"],
    "edit_save": ["save editing"], "edit_cancel": ["cancel editing"],
}

LEGACY_FOOTER = "by JEB | {project} | {id}"
DEFAULT_FOOTER = "CaptoTest | {project}"


def _rename(mapping, names):
    if not isinstance(mapping, dict):
        return mapping
    result = {}
    for key, value in mapping.items():
        translated = names.get(key, key)
        if translated in result:
            if type(result[translated]) is not type(value) or result[translated] != value:
                raise ValueError(f"Clave de configuración duplicada: {translated}")
            continue
        result[translated] = value
    return result


def decode_config(value):
    """Acepta claves canónicas y españolas, detectando entradas ambiguas."""
    if not isinstance(value, dict):
        return value
    keys = {translated: canonical for canonical, translated in SPANISH_KEYS.items()}
    names = {value: key for key, value in SPANISH_ACTIONS.items()}
    data = {}
    for original, item in value.items():
        key = keys.get(original, original)
        if key == "aliases":
            item = _rename(item, names)
        elif key == "aliases_by_language" and isinstance(item, dict):
            item = {language: _rename(aliases, names) for language, aliases in item.items()}
        elif key in SPANISH_VALUES and isinstance(item, str):
            item = {translated: canonical for canonical, translated in SPANISH_VALUES[key].items()}.get(item, item)
        elif key == "report_footer" and item == LEGACY_FOOTER:
            item = DEFAULT_FOOTER
        if key in data:
            previous = data[key]
            if type(previous) is type(item) and previous == item:
                continue
            if key == "aliases" and isinstance(previous, dict) and isinstance(item, dict):
                overlap = previous.keys() & item.keys()
                if all(previous[action] == item[action] for action in overlap):
                    data[key] = {**previous, **item}
                    continue
            if key == "voice_aliases_version" and type(previous) is int and type(item) is int:
                if {previous, item} == {2, 3}:
                    data[key] = 2
                    continue
            raise ValueError(f"Clave de configuración duplicada: {key}")
        data[key] = item
    return data


def encode_config(value):
    """Serializa claves y valores de opciones en el idioma seleccionado."""
    data = deepcopy(value)
    if data.get("language", "es") != "es":
        return data
    if isinstance(data.get("aliases"), dict):
        data["aliases"] = _rename(data["aliases"], SPANISH_ACTIONS)
    if isinstance(data.get("aliases_by_language"), dict):
        data["aliases_by_language"] = {language: _rename(aliases, SPANISH_ACTIONS)
                                       for language, aliases in data["aliases_by_language"].items()}
    for key, values in SPANISH_VALUES.items():
        if key in data and isinstance(data[key], str):
            data[key] = values.get(data[key], data[key])
    return _rename(data, SPANISH_KEYS)


def switch_language(value, language, spanish_aliases):
    """Conserva las frases personalizadas de cada idioma."""
    if language not in ("es", "en"):
        raise ValueError("El idioma debe ser es o en.")
    data = deepcopy(value)
    current = data.get("language", "es")
    banks = data.setdefault("aliases_by_language", {})
    if not isinstance(banks, dict):
        raise ValueError("Los comandos por idioma deben ser un objeto.")
    banks[current] = deepcopy(data["aliases"])
    defaults = spanish_aliases if language == "es" else ENGLISH_ALIASES
    data["aliases"] = deepcopy(banks.get(language, defaults))
    data["language"] = language
    banks[language] = deepcopy(data["aliases"])
    return data
