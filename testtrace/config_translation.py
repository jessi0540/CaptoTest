"""Traducción del archivo de configuración sin modificar datos del usuario."""
from copy import deepcopy


SPANISH_KEYS = {
    "project": "proyecto", "system": "sistema", "module": "modulo",
    "environment": "ambiente", "build": "compilacion", "executor": "ejecutor",
    "role": "rol", "mode": "modo", "monitor": "monitor",
    "evidence_dir": "carpeta_evidencias", "screenshots_dir": "carpeta_capturas",
    "folder_pattern": "patron_carpeta", "report_header": "encabezado_reporte",
    "report_footer": "pie_reporte", "report_footer_image": "imagen_pie_reporte",
    "report_theme": "tema_reporte", "language": "idioma",
    "capture_descriptions": "descripciones_captura", "capture_edit_mode": "modo_edicion_captura",
    "include_cursor": "incluir_cursor", "highlight_clicks": "resaltar_clics",
    "voice_aliases_version": "version_alias_voz", "voice_model": "modelo_voz",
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
    "mode": {"guided": "guiado", "meeting": "reunion"},
    "report_theme": {"auto": "automatico", "light": "claro", "dark": "oscuro"},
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


def _rename(mapping, names):
    if not isinstance(mapping, dict):
        return mapping
    result = {}
    for key, value in mapping.items():
        translated = names.get(key, key)
        if translated in result:
            raise ValueError(f"Clave de configuración duplicada: {translated}")
        result[translated] = value
    return result


def decode_config(value):
    """Acepta claves canónicas y españolas, detectando entradas ambiguas."""
    data = _rename(value, {value: key for key, value in SPANISH_KEYS.items()})
    if not isinstance(data, dict):
        return data
    names = {value: key for key, value in SPANISH_ACTIONS.items()}
    if "aliases" in data:
        data["aliases"] = _rename(data["aliases"], names)
    if isinstance(data.get("aliases_by_language"), dict):
        data["aliases_by_language"] = {language: _rename(aliases, names)
                                       for language, aliases in data["aliases_by_language"].items()}
    for key, values in SPANISH_VALUES.items():
        if key in data and isinstance(data[key], str):
            data[key] = {translated: canonical for canonical, translated in values.items()}.get(data[key], data[key])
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
