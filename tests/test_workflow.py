import json
import re
import threading
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

import pytest
from PIL import Image

from captotest.reports import export
from captotest.config_translation import decode_config, encode_config, switch_language
from captotest.gui import App
from captotest.i18n import text
from captotest.storage import (
    Store, config, default_evidence_dir, read_json, resources, save_config, validate_config,
)
from captotest import voice
from captotest.voice import action_for


@pytest.fixture(autouse=True)
def isolate_user_data(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "localappdata"))
    monkeypatch.setattr(App, "start_print_screen_hotkey", lambda self: None)


@pytest.fixture
def profile(tmp_path):
    value = read_json(resources() / "config.example.json")
    value["evidence_dir"] = str(tmp_path / "evidence")
    return value


def image(target, monitor):
    Image.new("RGB", (200, 100), "white").save(target)


def test_sessions_are_independent_and_reopenable(tmp_path, profile):
    store = Store(tmp_path / "state")
    first = store.start("case", "Renovación", profile)
    item = store.capture("Captura inicial", grabber=image)
    store.finish("Fallado")
    second = store.start("case", "Renovación", profile)
    store.capture("Otro intento", grabber=image)
    store.finish("Pasado")
    folder, saved = store.get(first["id"])
    assert first["id"] != second["id"]
    assert saved["result"] == "Fallado"
    assert (folder / item["file"]).is_file()
    assert len(export(folder, saved, "both")) == 2
    assert store.get(second["id"])[1]["result"] == "Pasado"


@pytest.mark.parametrize("reopen", [True, False])
def test_interrupted_finish_preserves_evidence_and_allows_next_run(tmp_path, profile, monkeypatch, reopen):
    from captotest import storage

    store = Store(tmp_path / "state")
    first = store.start("case", "Primero", profile)
    capture = store.capture("Evidencia", grabber=image)
    folder, _ = store.get()
    original = (folder / capture["file"]).read_bytes()
    replace = storage.os.replace

    def interrupt_index(source, target):
        if target == store.state_path:
            raise OSError("interrupted index write")
        return replace(source, target)

    with monkeypatch.context() as patch:
        patch.setattr(storage.os, "replace", interrupt_index)
        with pytest.raises(OSError, match="interrupted index write"):
            store.finish("Pasado")

    assert read_json(store.state_path)["active"] == first["id"]
    manifest = (folder / "session.json").read_bytes()
    if reopen:
        store = Store(store.base)
        assert store.active() is None
        assert read_json(store.state_path)["active"] is None
    second = store.start("case", "Segundo", profile)
    assert store.active()["id"] == second["id"]
    saved_folder, saved = store.get(first["id"])
    assert saved["finished_at"] and saved["result"] == "Pasado"
    assert (saved_folder / "session.json").read_bytes() == manifest
    assert (saved_folder / capture["file"]).read_bytes() == original


def test_interrupted_manifest_write_keeps_paused_run_active(tmp_path, profile, monkeypatch):
    from captotest import storage

    store = Store(tmp_path / "state")
    store.start("case", "Pendiente", profile)
    paused = store.pause()

    def interrupt_manifest(path, data):
        assert path.name == "session.json"
        raise OSError("interrupted manifest write")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "write_json", interrupt_manifest)
        with pytest.raises(OSError, match="interrupted manifest write"):
            store.finish("Pasado")

    reopened = Store(store.base)
    assert reopened.active() == paused
    with pytest.raises(ValueError, match="activa"):
        reopened.start("case", "Segundo", profile)
    reopened.finish("Pasado")
    assert reopened.active() is None


def test_evidence_folder_names_are_readable_and_unique(tmp_path, profile):
    store = Store(tmp_path / "state")
    first = store.start("case", "Renovación de póliza", profile)
    first_folder, _ = store.get(first["id"])
    store.finish("Pasado")
    second = store.start("case", "Renovación de póliza", profile)
    second_folder, _ = store.get(second["id"])
    assert re.fullmatch(r"Renovación de póliza_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}", first_folder.name)
    assert re.fullmatch(r"Renovación de póliza_\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}(?:_02)?",
                        second_folder.name)
    assert first_folder != second_folder
    assert first_folder.parent == second_folder.parent


def test_same_second_collision_uses_suffix_and_preserves_sessions(tmp_path, profile, monkeypatch):
    from datetime import datetime
    import captotest.storage as storage

    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 3, 17, 35, 47)

    monkeypatch.setattr(storage, "datetime", FixedClock)
    store = Store(tmp_path / "state")
    first = store.start("case", "Caso", profile)
    store.finish("Pasado")
    second = store.start("case", "Caso", profile)
    assert store.get(first["id"])[0].name == "Caso_2026-12-03_17-35-47"
    assert store.get(second["id"])[0].name == "Caso_2026-12-03_17-35-47_02"


def test_report_names_match_safe_case_name_for_all_formats(tmp_path, profile):
    store = Store(tmp_path / "state")
    store.start("case", "Renovación: póliza/QA", profile)
    folder, session = store.finish("Pasado")
    (folder / "reporte.pdf").write_bytes(b"reporte anterior")
    paths = export(folder, session, "both") + export(folder, session, "html")
    assert {path.name for path in paths} == {
        "Renovación_ póliza_QA.docx", "Renovación_ póliza_QA.pdf", "Renovación_ póliza_QA.html",
    }
    assert all(path.is_file() for path in paths)
    assert (folder / "reporte.pdf").read_bytes() == b"reporte anterior"


@pytest.mark.parametrize(("language", "expected"), [("es", "1 captura"), ("en", "1 capture")])
def test_html_report_uses_singular_for_one_capture(tmp_path, monkeypatch, profile, language, expected):
    import captotest.reports as reports

    profile["language"] = language
    store = Store(tmp_path / "state")
    store.start("case", "Example", profile)
    store.capture("Example", grabber=image)
    folder, session = store.finish("Passed")
    monkeypatch.setattr(reports, "config", lambda: profile)
    path, = export(folder, session, "html")
    assert f"<span>{expected}</span>" in path.read_text(encoding="utf-8")


@pytest.mark.parametrize(("name", "expected"), [("CON", "_CON"), ("..", "ejecucion")])
def test_report_filename_handles_windows_reserved_names(tmp_path, profile, name, expected):
    store = Store(tmp_path / "state")
    store.start("case", name, profile)
    folder, session = store.finish("Pasado")
    path, = export(folder, session, "html")
    assert path.name == f"{expected}.html"


def test_default_evidence_folder_uses_documents_location(monkeypatch, tmp_path):
    monkeypatch.setattr("captotest.storage.documents_dir", lambda: tmp_path / "Documents")
    assert default_evidence_dir() == tmp_path / "Documents" / "CaptoTest" / "Evidencias"


def test_legacy_locations_remain_available_without_copying(monkeypatch, tmp_path):
    from captotest.storage import default_screenshots_dir, user_dir

    documents = tmp_path / "Documents"
    monkeypatch.setattr("captotest.storage.documents_dir", lambda: documents)
    legacy_state = tmp_path / "localappdata" / "TestTrace"
    legacy_state.mkdir(parents=True)
    (legacy_state / "state.json").write_text('{"active": null, "sessions": {}}', encoding="utf-8")
    evidence = documents / "TestTrace" / "Evidencias"
    screenshots = documents / "TestTrace" / "Capturas"
    evidence.mkdir(parents=True)
    screenshots.mkdir(parents=True)
    assert user_dir() == legacy_state
    assert user_dir() == legacy_state
    assert default_evidence_dir() == evidence
    assert default_screenshots_dir() == screenshots
    assert not (legacy_state.parent / "CaptoTest").exists()


def test_conflicting_state_locations_are_not_silently_overwritten(tmp_path):
    from captotest.storage import user_dir

    root = tmp_path / "localappdata"
    (root / "TestTrace").mkdir(parents=True)
    (root / "CaptoTest").mkdir()
    with pytest.raises(ValueError, match="dos carpetas de configuración"):
        user_dir()


def test_existing_session_and_settings_remain_accessible(tmp_path, profile):
    root = tmp_path / "localappdata"
    legacy = root / "TestTrace"
    store = Store(legacy)
    session = store.start("case", "Caso anterior", profile)
    store.capture("Evidencia anterior", grabber=image)
    folder, _ = store.finish("Pasado")
    (legacy / "config.json").write_text(json.dumps(profile), encoding="utf-8")

    assert config()["evidence_dir"] == profile["evidence_dir"]
    reopened_folder, reopened = Store().get(session["id"])
    assert reopened_folder == folder
    assert reopened["captures"][0]["description"] == "Evidencia anterior"
    assert (reopened_folder / reopened["captures"][0]["file"]).is_file()
    assert not (root / "CaptoTest").exists()


def test_moved_legacy_folders_preserve_session_and_config_paths(tmp_path, monkeypatch, profile):
    from captotest.cli import main
    from captotest.storage import default_screenshots_dir

    documents = tmp_path / "Documents"
    monkeypatch.setattr("captotest.storage.documents_dir", lambda: documents)
    local = tmp_path / "localappdata"
    legacy_state = local / "TestTrace"
    legacy_documents = documents / "TestTrace"
    legacy_documents.mkdir(parents=True)
    profile["evidence_dir"] = str(legacy_documents / "Evidencias")
    profile["screenshots_dir"] = str(legacy_documents / "Capturas")
    store = Store(legacy_state)
    session = store.start("case", "Caso anterior", profile)
    store.capture("Evidencia", grabber=image)
    folder, _ = store.finish("Pasado")
    (legacy_state / "config.json").write_text(json.dumps(profile), encoding="utf-8")
    old_manifest = folder / "session.json"

    legacy_documents.rename(documents / "CaptoTest")
    legacy_state.rename(local / "CaptoTest")

    settings = config()
    assert settings["evidence_dir"] == str(documents / "CaptoTest" / "Evidencias")
    assert settings["screenshots_dir"] == str(documents / "CaptoTest" / "Capturas")
    assert config() == settings
    assert default_screenshots_dir() == documents / "CaptoTest" / "Capturas"
    reopened_folder, reopened = Store().get(session["id"])
    assert reopened_folder == documents / "CaptoTest" / "Evidencias" / folder.name
    assert (reopened_folder / reopened["captures"][0]["file"]).is_file()
    assert main(["report", "--session", str(old_manifest), "--format", "html"]) == 0
    assert (reopened_folder / "Caso anterior.html").is_file()


def test_legacy_path_is_not_redirected_when_old_folder_exists(tmp_path, monkeypatch):
    from captotest.storage import resolve_legacy_path

    documents = tmp_path / "Documents"
    monkeypatch.setattr("captotest.storage.documents_dir", lambda: documents)
    legacy = documents / "TestTrace"
    legacy.mkdir(parents=True)
    (documents / "CaptoTest").mkdir()
    path = legacy / "Evidencias" / "caso"
    assert resolve_legacy_path(path) == path
    assert resolve_legacy_path(tmp_path / "otra-carpeta") == tmp_path / "otra-carpeta"


def test_moved_local_state_preserves_sessions_stored_inside_it(tmp_path, profile):
    local = tmp_path / "localappdata"
    legacy = local / "TestTrace"
    profile["evidence_dir"] = str(legacy / "evidencias")
    profile["report_footer_image"] = str(legacy / "logo.png")
    store = Store(legacy)
    session = store.start("case", "Caso local", profile)
    folder, _ = store.finish("Pasado")
    (legacy / "config.json").write_text(json.dumps(profile), encoding="utf-8")
    legacy.rename(local / "CaptoTest")

    settings = config()
    assert settings["evidence_dir"] == str(local / "CaptoTest" / "evidencias")
    assert settings["report_footer_image"] == str(local / "CaptoTest" / "logo.png")
    assert Store().get(session["id"])[0] == local / "CaptoTest" / "evidencias" / folder.name


def test_cli_reports_conflicting_state_locations(tmp_path, capsys):
    from captotest.cli import main

    root = tmp_path / "localappdata"
    (root / "TestTrace").mkdir(parents=True)
    (root / "CaptoTest").mkdir()
    assert main(["status"]) == 1
    assert "dos carpetas de configuración" in capsys.readouterr().err


def test_legacy_config_is_migrated_and_backed_up(tmp_path, monkeypatch, profile):
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    legacy = {key: value for key, value in profile.items()
              if key not in ("folder_pattern", "language", "voice_aliases_version")}
    legacy["aliases"] = {key: profile["aliases"][key] for key in ("start", "capture", "finding", "finish")}
    legacy["aliases"]["start"] = ["inicia captura", "mi comando anterior"]
    (tmp_path / "config.json").write_text(json.dumps(legacy), encoding="utf-8")
    updated = config()
    assert updated["folder_pattern"] == "{name}_{date}_{time}"
    assert updated["language"] == "es"
    assert updated["voice_aliases_version"] == 3
    assert "iniciar ejecución" in updated["aliases"]["start"]
    assert "mi comando anterior" in updated["aliases"]["start"]
    assert "save_description" in updated["aliases"]
    assert decode_config(json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))) == updated
    assert decode_config(json.loads((tmp_path / "config.last-good.json").read_text(encoding="utf-8"))) == updated


def test_migration_updates_old_default_but_keeps_custom_pattern(tmp_path, monkeypatch, profile):
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    path = tmp_path / "config.json"
    profile["folder_pattern"] = "{date}_{name}_{number}"
    path.write_text(json.dumps(profile), encoding="utf-8")
    assert config()["folder_pattern"] == "{name}_{date}_{time}"
    profile["folder_pattern"] = "{name}-{number}"
    path.write_text(json.dumps(profile), encoding="utf-8")
    assert config()["folder_pattern"] == "{name}-{number}"


def test_header_brand_migration_preserves_custom_text(tmp_path, monkeypatch, profile):
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    path = tmp_path / "config.json"
    profile["report_header"] = "TestTrace | {title} | {name}"
    path.write_text(json.dumps(profile), encoding="utf-8")
    assert config()["report_header"] == "CaptoTest | {title} | {name}"
    assert config()["report_header"] == "CaptoTest | {title} | {name}"
    profile["report_header"] = "Cabecera personalizada | {name}"
    path.write_text(json.dumps(profile), encoding="utf-8")
    assert config()["report_header"] == "Cabecera personalizada | {name}"


def test_alias_migration_keeps_custom_phrases_and_adds_editor_commands(tmp_path, monkeypatch, profile):
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    profile["voice_aliases_version"] = 2
    profile["aliases"]["capture"] = ["perico"]
    profile["aliases"] = {key: phrases for key, phrases in profile["aliases"].items()
                          if not key.startswith("edit_")}
    (tmp_path / "config.json").write_text(json.dumps(profile), encoding="utf-8")
    migrated = config()
    assert migrated["aliases"]["capture"] == ["perico"]
    assert migrated["aliases"]["edit_circle"] == ["editor círculo", "editor circulo"]


def test_localized_config_roundtrip_preserves_custom_phrases(tmp_path, monkeypatch, profile):
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    profile["aliases"]["capture"] = ["mi captura"]
    profile["project"] = "Proyecto propio"
    spanish_defaults = read_json(resources() / "config.example.json")["aliases"]
    save_config(profile)
    spanish_json = read_json(tmp_path / "config.json")
    assert spanish_json["idioma"] == "es"
    assert spanish_json["comandos"]["captura"] == ["mi captura"]
    assert "project" not in spanish_json
    english = switch_language(config(), "en", spanish_defaults)
    english["aliases"]["capture"] = ["my screenshot"]
    save_config(english)
    english_json = read_json(tmp_path / "config.json")
    assert english_json["language"] == "en"
    assert english_json["aliases"]["capture"] == ["my screenshot"]
    assert english_json["project"] == "Proyecto propio"
    spanish = switch_language(config(), "es", spanish_defaults)
    save_config(spanish)
    assert config()["aliases"]["capture"] == ["mi captura"]
    assert config()["aliases_by_language"]["en"]["capture"] == ["my screenshot"]
    assert decode_config(encode_config(config())) == config()


def test_localized_config_rejects_duplicate_translated_keys(profile):
    profile["proyecto"] = "otro"
    with pytest.raises(ValueError, match="duplicada"):
        decode_config(profile)


def test_old_executable_mixed_config_recovers_without_losing_aliases(tmp_path, monkeypatch, profile):
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    profile["aliases"]["edit_circle"] = ["mi círculo"]
    localized = encode_config(profile)
    legacy = {key: value for key, value in profile.items()
              if key not in ("capture_descriptions", "capture_edit_mode", "highlight_clicks",
                             "include_cursor", "report_footer_image", "screenshots_dir")}
    legacy["voice_aliases_version"] = 2
    legacy["report_footer"] = "by JEB | {project} | {id}"
    legacy["aliases"] = {key: value for key, value in profile["aliases"].items()
                         if not key.startswith("edit_")}
    mixed = {**localized, **legacy}
    path = tmp_path / "config.json"
    path.write_text(json.dumps(mixed, ensure_ascii=False), encoding="utf-8")
    with pytest.warns(RuntimeWarning, match="duplicadas"):
        recovered = config()
    assert recovered == profile
    assert decode_config(read_json(path)) == profile
    backups = list(tmp_path.glob("config.mixed-*.json"))
    assert len(backups) == 1
    assert read_json(backups[0]) == mixed
    assert config() == profile
    assert len(list(tmp_path.glob("config.mixed-*.json"))) == 1


def test_mixed_config_with_conflicting_aliases_is_not_silently_discarded(profile):
    mixed = encode_config(profile)
    mixed["aliases"] = {"capture": ["different custom phrase"]}
    with pytest.raises(ValueError, match="duplicada"):
        decode_config(mixed)


def test_pause_blocks_captures_until_resumed(tmp_path, profile):
    store = Store(tmp_path / "state")
    store.start("case", "Prueba", profile)
    paused = store.pause()
    assert paused["paused"] is True
    with pytest.raises(ValueError, match="pausada"):
        store.capture(grabber=image)
    resumed = store.resume()
    assert resumed["paused"] is False
    store.capture(grabber=image)
    assert len(store.get()[1]["captures"]) == 1


def test_invalid_config_restores_last_good_copy(tmp_path, monkeypatch, profile):
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    save_config(profile)
    (tmp_path / "config.json").write_text("{invalid", encoding="utf-8")
    with pytest.warns(RuntimeWarning, match="Se restauró"):
        recovered = config()
    assert recovered == profile
    assert decode_config(json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))) == profile
    assert list(tmp_path.glob("config.invalid-*.json"))


def test_folder_pattern_rejects_unknown_tokens_and_paths(profile):
    profile["folder_pattern"] = "{unknown}"
    with pytest.raises(ValueError, match="solo admite"):
        validate_config(profile)
    profile["folder_pattern"] = "..\\{name}"
    with pytest.raises(ValueError, match="sin rutas"):
        validate_config(profile)


def test_html_report_is_self_contained(tmp_path, profile):
    store = Store(tmp_path / "state")
    store.start("case", "Caso <prueba>", profile)
    store.capture("Captura & evidencia", grabber=image)
    folder, session = store.finish("Pasado")
    report, = export(folder, session, "html")
    html = report.read_text(encoding="utf-8")
    assert "<title>Caso &lt;prueba&gt; — CaptoTest</title>" in html
    assert "CaptoTest | Caso de prueba" in html
    assert "data:image/png;base64," in html
    assert 'id="viewer"' in html and "ArrowRight" in html
    assert "Caso &lt;prueba&gt;" in html
    assert "Captura &amp; evidencia" in html


@pytest.mark.parametrize(("language", "finding_label", "previous_label"), [
    ("es", "Hallazgo", "Captura anterior"),
    ("en", "Finding", "Previous capture"),
])
def test_html_report_marks_findings_and_links_previous_capture(
        tmp_path, profile, monkeypatch, language, finding_label, previous_label):
    monkeypatch.setattr("captotest.reports.config", lambda: {"language": language})
    store = Store(tmp_path / "state")
    store.start("case", "Caso", profile)
    normal = store.capture("Captura normal", grabber=image)
    marked = store.capture("Error & detalle", finding=True, grabber=image)
    store.capture("Otra captura", grabber=image)
    folder, session = store.finish("Fallado")
    session["captures"] = [session["captures"][0], session["captures"][2], session["captures"][1]]

    report, = export(folder, session, "html")
    html = report.read_text(encoding="utf-8")
    figures = re.findall(r"<figure\b.*?</figure>", html, re.DOTALL)
    assert len(figures) == 3
    assert 'id="capture-1"' in figures[0]
    assert 'class="tag"' not in figures[0]
    assert 'class="tag"' not in figures[1]
    assert "Captura normal" in figures[0]
    assert f'<span class="tag">{finding_label}</span>' in figures[2]
    assert f'<a href="#capture-1">{previous_label}: 1</a>' in figures[2]
    assert "Error &amp; detalle" in figures[2]
    assert all("data:image/png;base64," in figure for figure in figures)
    assert normal["id"] not in html and marked["id"] not in html


def test_html_finding_without_available_previous_capture_has_no_link(tmp_path, profile):
    store = Store(tmp_path / "state")
    store.start("case", "Caso", profile)
    store.capture("Primer hallazgo", finding=True, grabber=image)
    store.capture("Segundo hallazgo", finding=True, grabber=image)
    folder, session = store.finish("Fallado")
    session["findings"][1]["previous_capture_id"] = "missing"

    report, = export(folder, session, "html")
    figures = re.findall(r"<figure\b.*?</figure>", report.read_text(encoding="utf-8"), re.DOTALL)
    assert len(figures) == 2
    assert all('<span class="tag">Hallazgo</span>' in figure for figure in figures)
    assert all('<a href="#capture-' not in figure for figure in figures)


def test_english_reports_translate_labels_and_preserve_user_text(tmp_path, profile, monkeypatch):
    from docx import Document

    monkeypatch.setattr("captotest.reports.config", lambda: {"language": "en"})
    store = Store(tmp_path / "state")
    store.start("case", "Caso @@EVIDENCE_LABEL@@", profile)
    store.capture("Descripción propia", grabber=image)
    folder, session = store.finish("Pasado")
    docx, pdf, html = export(folder, session, "all")
    document = Document(str(docx))
    assert document.paragraphs[0].text == "Test case"
    assert any("Evidence" in paragraph.text for paragraph in document.paragraphs)
    assert document.tables[0].cell(6, 1).text == "Passed"
    assert "Page" in document.sections[0].footer.paragraphs[0].text
    assert pdf.stat().st_size > 0
    page = html.read_text(encoding="utf-8")
    assert '<html lang="en"' in page
    assert "Run details" in page and "Evidence" in page and "Previous" in page
    assert "Result: Passed" in page
    assert "Descripción propia" in page
    assert "Caso @@EVIDENCE_LABEL@@" in page
    assert "Datos de la ejecución" not in page


def test_reports_use_configurable_header_and_footer(tmp_path, profile):
    store = Store(tmp_path / "state")
    store.start("case", "Caso cabecera", profile)
    store.capture("Evidencia", grabber=image)
    folder, session = store.finish("Pasado")
    paths = export(folder, session, "all", header="ENC {name} {project}", footer="PIE {id} | {executor}")
    assert [path.suffix for path in paths] == [".docx", ".pdf", ".html"]
    html = paths[2].read_text(encoding="utf-8")
    assert f"ENC Caso cabecera {profile['project']}" in html
    assert f"PIE  | {profile['executor']}" not in html
    assert session["id"] not in html
    from docx import Document
    section = Document(str(paths[0])).sections[0]
    assert section.header.paragraphs[0].text == f"ENC Caso cabecera {profile['project']}"
    assert session["id"] not in section.footer.paragraphs[0].text


def test_footer_png_is_embedded_in_all_report_formats(tmp_path, profile, monkeypatch):
    import base64
    from docx import Document

    logo = tmp_path / "logo.png"
    Image.new("RGBA", (100, 25), (30, 50, 90, 180)).save(logo)
    monkeypatch.setattr("captotest.reports.config", lambda: {
        "report_footer": "Pie personalizado", "report_footer_image": str(logo),
    })
    store = Store(tmp_path / "state")
    store.start("document", "Guía", profile)
    folder, session = store.finish("No aplica")
    docx, pdf, html = export(folder, session, "all")
    section = Document(str(docx)).sections[0]
    assert "Pie personalizado" in section.footer.paragraphs[0].text
    assert section.footer.part.rels
    with ZipFile(docx) as document:
        assert any(document.read(name) == logo.read_bytes()
                   for name in document.namelist() if name.startswith("word/media/"))
    assert b"/Subtype /Image" in pdf.read_bytes()
    html_text = html.read_text(encoding="utf-8")
    assert base64.b64encode(logo.read_bytes()).decode("ascii") in html_text
    assert "Pie personalizado" in html_text


def test_footer_rejects_non_png_before_creating_reports(tmp_path, profile, monkeypatch):
    logo = tmp_path / "logo.jpg"
    Image.new("RGB", (4, 4)).save(logo)
    monkeypatch.setattr("captotest.reports.config", lambda: {"report_footer_image": str(logo)})
    store = Store(tmp_path / "state")
    store.start("document", "Guía", profile)
    folder, session = store.finish("No aplica")
    with pytest.raises(ValueError, match="PNG"):
        export(folder, session, "all")
    assert not list(folder.glob("*.docx"))


def test_compare_captures_highlights_exact_changes_without_modifying_originals(tmp_path):
    from captotest.image_comparison import compare_images

    before = tmp_path / "before.png"
    after = tmp_path / "after.png"
    Image.new("RGBA", (4, 3), "white").save(before)
    with Image.open(before) as image:
        updated = image.copy()
    updated.putpixel((1, 2), (255, 255, 254, 255))
    updated.putpixel((3, 0), (255, 255, 255, 254))
    updated.save(after)
    originals = before.read_bytes(), after.read_bytes()
    comparison, changed, total = compare_images(before, after)
    assert (changed, total) == (2, 12)
    assert comparison.getpixel((1, 2)) != updated.getpixel((1, 2))
    assert comparison.getpixel((0, 0)) == updated.getpixel((0, 0))
    assert (before.read_bytes(), after.read_bytes()) == originals


def test_compare_captures_requires_matching_dimensions(tmp_path):
    from captotest.image_comparison import compare_images

    first, second = tmp_path / "first.png", tmp_path / "second.png"
    Image.new("RGB", (4, 3)).save(first)
    Image.new("RGB", (5, 3)).save(second)
    with pytest.raises(ValueError, match="mismas dimensiones"):
        compare_images(first, second)


@pytest.mark.parametrize("tool", ["circle", "rectangle", "arrow", "text", "blur"])
def test_image_editor_does_not_change_original(tool):
    from captotest.image_editor import apply_edit

    original = Image.new("RGB", (100, 100), "white")
    original.putpixel((50, 50), (0, 0, 0))
    changed = apply_edit(original, tool, (20, 20), (80, 80), "Nota")
    assert original.getpixel((20, 20)) == (255, 255, 255)
    assert changed.tobytes() != original.tobytes()


def test_image_editor_crop_and_horizontal_arrow():
    from captotest.image_editor import apply_edit

    original = Image.new("RGB", (100, 80), "white")
    assert apply_edit(original, "crop", (60, 50), (10, 20)).size == (50, 30)
    arrow = apply_edit(original, "arrow", (10, 40), (90, 40))
    assert arrow.getpixel((50, 40)) == (255, 0, 0)
    with pytest.raises(ValueError, match="zona"):
        apply_edit(original, "crop", (10, 10), (10, 20))


def test_session_edited_capture_keeps_original(tmp_path, profile):
    store = Store(tmp_path / "state")
    store.start("case", "Caso", profile)
    capture = store.capture(grabber=image)
    folder, _ = store.get()
    original = folder / capture["file"]
    original_bytes = original.read_bytes()
    edited = Image.new("RGB", (200, 100), "red")
    store.edit_capture(capture["id"], edited)
    saved = store.active()["captures"][0]
    assert saved["file"] != capture["file"]
    assert original.read_bytes() == original_bytes
    with Image.open(folder / saved["file"]) as result:
        assert result.getpixel((0, 0)) == (255, 0, 0)


def test_capture_draws_cursor_and_last_click_in_monitor_coordinates(tmp_path, monkeypatch):
    import mss
    import captotest.storage as storage
    import captotest.windows_capture as windows_capture

    class Shot:
        size = (100, 100)
        bgra = Image.new("RGB", size, "white").tobytes("raw", "BGRX")

    class Screen:
        monitors = [{}, {"left": -100, "top": 50, "width": 100, "height": 100}]

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def grab(self, monitor):
            return Shot()

    def fake_cursor(image, monitor):
        image.putpixel((0, 0), (0, 0, 0))
        return image

    monkeypatch.setattr(mss, "mss", lambda: Screen())
    monkeypatch.setattr(windows_capture, "draw_cursor", fake_cursor)
    target = tmp_path / "capture.png"
    storage.capture_screen(target, 1, include_cursor=True, click_position=(-50, 100))
    with Image.open(target) as result:
        assert result.getpixel((0, 0)) == (0, 0, 0)
        assert result.getpixel((50, 38)) == (255, 0, 0)
        assert result.getpixel((50, 50)) == (255, 255, 255)


def test_cli_reports_click_tracking_is_gui_only(tmp_path, profile):
    store = Store(tmp_path / "state")
    profile["highlight_clicks"] = True
    store.start("case", "Caso", profile)
    with pytest.raises(ValueError, match="interfaz gráfica"):
        store.capture()
    assert store.active()["captures"] == []


def test_manual_editor_can_edit_and_save(tmp_path, monkeypatch):
    import tkinter as tk
    from captotest.image_editor import ImageEditor

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    saved = []
    try:
        editor = ImageEditor(root, Image.new("RGB", (100, 100), "white"), saved.append, lambda: None)
        editor.edit("rectangle", (10, 10), (40, 40))
        assert editor.image.tobytes() != Image.new("RGB", (100, 100), "white").tobytes()
        assert editor.history
        editor.save()
        assert len(saved) == 1
        assert root.grab_current() is None
    finally:
        root.destroy()


def test_reports_do_not_show_internal_finding_ids_or_generic_notes(tmp_path, profile):
    from docx import Document

    store = Store(tmp_path / "state")
    store.start("case", "Caso", profile)
    capture = store.capture(finding=True, grabber=image)
    finding = store.get()[1]["findings"][0]
    defect = store.create_defect(finding["id"], [capture["id"]], "Defecto",
                                 "Esperado", "Real", "Alta", "Alta")
    folder, session = store.get(defect["id"])
    docx, html = export(folder, session, "docx")[0], export(folder, session, "html")[0]
    document = Document(str(docx))
    text = "\n".join(p.text for p in document.paragraphs)
    text += "\n".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)
    text += document.sections[0].footer.paragraphs[0].text
    html_text = html.read_text(encoding="utf-8")
    for identifier in (session["id"], finding["id"], session["origin"]["session_id"]):
        assert identifier not in text
        assert identifier not in html_text
    assert "Sin descripción" not in text
    assert "Sin descripción" not in html_text


def test_general_document_with_captures_has_footer_without_test_result(tmp_path, profile):
    from docx import Document

    store = Store(tmp_path / "state")
    store.start("document", "Guía visual", profile)
    store.capture("Abrir la aplicación", grabber=image)
    folder, session = store.finish("No aplica")
    docx, html = export(folder, session, "docx", footer="Pie {name}")[0], export(
        folder, session, "html", footer="Pie {name}"
    )[0]
    document = Document(str(docx))
    html_text = html.read_text(encoding="utf-8")
    assert document.paragraphs[0].text == "Documento"
    assert "Pie Guía visual" in document.sections[0].footer.paragraphs[0].text
    assert "Abrir la aplicación" in html_text
    assert "Resultado:" not in html_text
    assert "Pie Guía visual" in html_text


def test_capture_description_preference_is_per_run(tmp_path, profile):
    store = Store(tmp_path / "state")
    store.start("case", "Caso", profile)
    store.set_capture_descriptions(False)
    assert store.active()["profile"]["capture_descriptions"] is False
    store.finish("Pasado")
    store.start("case", "Otro", profile)
    assert store.active()["profile"]["capture_descriptions"] is True
    profile["capture_descriptions"] = "false"
    with pytest.raises(ValueError, match="descripciones"):
        validate_config(profile)


@pytest.mark.parametrize(("button_text", "future"), [
    ("No pedir más en esta ejecución", False),
    ("No pedir más, tampoco en futuras ejecuciones", True),
])
def test_description_dialog_can_disable_prompts(tmp_path, monkeypatch, button_text, future):
    import tkinter as tk
    from tkinter import ttk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    try:
        app = App(root)
        settings = config()
        settings["evidence_dir"] = str(tmp_path / "evidence")
        save_config(settings)
        app.store.start("case", "Caso", config())
        capture = app.store.capture(grabber=image)

        def choose():
            dialog = next(w for w in root.winfo_children()
                          if isinstance(w, tk.Toplevel) and w.title() == "Descripción de la captura")
            entry = next(w for w in dialog.winfo_children() if isinstance(w, ttk.Entry))
            entry.insert(0, "Nota específica")
            next(w for w in dialog.winfo_children()
                 if isinstance(w, ttk.Button) and w.cget("text") == button_text).invoke()

        root.after(100, choose)
        app.describe(capture["id"])
        session = app.store.active()
        assert session["profile"]["capture_descriptions"] is False
        assert session["captures"][0]["description"] == "Nota específica"
        assert config()["capture_descriptions"] is not future
    finally:
        root.destroy()


def test_cli_hides_ids_and_reopens_a_manifest(tmp_path, monkeypatch, capsys):
    from captotest.cli import main
    import captotest.storage as storage

    monkeypatch.setattr(storage, "user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(storage, "capture_screen", image)
    settings = config()
    settings["evidence_dir"] = str(tmp_path / "evidence")
    save_config(settings)
    assert main(["start", "--type", "case", "--name", "Caso"]) == 0
    session = Store().active()
    assert session["id"] not in capsys.readouterr().out
    assert main(["capture"]) == 0
    assert session["id"] not in capsys.readouterr().out
    folder, _ = Store().get()
    assert main(["finish", "--result", "Pasado"]) == 0
    capsys.readouterr()
    assert main(["report", "--session", str(folder / "session.json"), "--format", "html"]) == 0
    assert (folder / "Caso.html").is_file()


def test_cli_accepts_both_languages_and_uses_selected_language(tmp_path, monkeypatch, capsys):
    from captotest.cli import main
    import captotest.storage as storage

    monkeypatch.setattr(storage, "user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(storage, "capture_screen", image)
    settings = config()
    settings["evidence_dir"] = str(tmp_path / "evidence")
    save_config(settings)
    assert main(["--idioma", "es", "iniciar", "--tipo", "caso", "--nombre", "Prueba"]) == 0
    assert "Ejecución iniciada: Prueba" in capsys.readouterr().out
    assert main(["--idioma", "es", "captura", "--descripcion", "Evidencia"]) == 0
    assert "Captura guardada." in capsys.readouterr().out
    assert main(["--language", "en", "finding", "--description", "Issue"]) == 0
    assert "Screenshot saved." in capsys.readouterr().out
    assert main(["--language", "en", "status"]) == 0
    assert "Active run: Prueba" in capsys.readouterr().out
    assert main(["--language", "en", "finish", "--result", "Passed"]) == 0
    assert "Evidence saved:" in capsys.readouterr().out
    assert main(["--language", "en", "finish", "--result", "Passed"]) == 1
    assert "There is no active run." in capsys.readouterr().err


@pytest.mark.parametrize(("language", "expected"), [("es", "opciones"), ("en", "options")])
def test_cli_help_respects_language(language, expected, capsys):
    from captotest.cli import main

    with pytest.raises(SystemExit) as exc:
        main(["--language", language, "--help"])
    assert exc.value.code == 0
    output = capsys.readouterr().out
    assert expected in output
    assert "start" in output and "iniciar" in output


def test_voice_filter_reduces_low_frequency_noise_and_keeps_stream_state():
    import math
    from array import array

    rate = 16000
    def signal(frequency):
        return array("h", (round(10000 * math.sin(2 * math.pi * frequency * i / rate))
                           for i in range(rate // 2))).tobytes()

    low, speech = signal(50), signal(1000)
    filtered_low = voice.LowFrequencyFilter().process(low)
    filtered_speech = voice.LowFrequencyFilter().process(speech)
    def rms(data):
        samples = array("h", data)
        return math.sqrt(sum(x * x for x in samples) / len(samples))

    assert rms(filtered_low) < rms(low) * 0.6
    assert rms(filtered_speech) > rms(speech) * 0.9
    stream = voice.LowFrequencyFilter()
    assert stream.process(speech[:3200]) + stream.process(speech[3200:]) == filtered_speech


def test_voice_passes_filtered_audio_to_recognizer(monkeypatch, tmp_path):
    import sys
    import types
    from array import array

    raw = array("h", [10000] * 1600).tobytes()
    received = []
    listener = voice.Voice(str(tmp_path), lambda text: None, pytest.fail)

    class Recognizer:
        def __init__(self, model, rate):
            assert rate == 16000

        def AcceptWaveform(self, chunk):
            received.append(chunk)
            listener.stop()
            return False

    class Stream:
        def __init__(self, **options):
            self.callback = options["callback"]

        def __enter__(self):
            self.callback(raw, 1600, None, None)

        def __exit__(self, *args):
            pass

    monkeypatch.setattr(voice, "_is_model", lambda path: True)
    monkeypatch.setitem(sys.modules, "sounddevice", types.SimpleNamespace(RawInputStream=Stream))
    monkeypatch.setitem(sys.modules, "vosk", types.SimpleNamespace(KaldiRecognizer=Recognizer, Model=lambda path: path))
    listener._run()
    assert len(received) == 1
    assert received[0] == voice.LowFrequencyFilter().process(raw)
    assert received[0] != raw


@pytest.mark.parametrize(("language", "dismiss"), [("es", False), ("en", True)])
def test_voice_tips_reminder_preference(tmp_path, monkeypatch, language, dismiss):
    import tkinter as tk
    from tkinter import ttk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    app = App.__new__(App)
    app.root = root
    app.tr = lambda key, **values: text(key, language, **values)
    try:
        app.show_voice_tips()
        window = next(widget for widget in root.winfo_children() if isinstance(widget, tk.Toplevel))
        buttons = [widget for child in window.winfo_children()
                   for frame in child.winfo_children() if isinstance(frame, ttk.Frame)
                   for widget in frame.winfo_children() if isinstance(widget, ttk.Button)]
        label = text("voice_tips_dismiss" if dismiss else "voice_tips_later", language)
        next(button for button in buttons if button.cget("text") == label).invoke()
        assert config()["voice_tips"] is (not dismiss)
        app.show_voice_tips()
        assert any(isinstance(widget, tk.Toplevel) for widget in root.winfo_children()) is (not dismiss)
    finally:
        root.destroy()


def test_standalone_capture_panel_uses_configured_folder(tmp_path, monkeypatch):
    import tkinter as tk
    from tkinter import ttk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    captures = tmp_path / "captures"
    captures.mkdir()
    image(captures / "primera.png", 1)
    settings = config()
    settings["screenshots_dir"] = str(captures)
    save_config(settings)
    try:
        app = App(root)
        app.screenshot_panel()
        root.update()
        panel = next(w for w in root.winfo_children()
                     if isinstance(w, tk.Toplevel) and w.title() == "Panel de capturas")
        content = next(w for w in panel.winfo_children() if isinstance(w, ttk.Frame))
        listing = next(w for w in content.winfo_children() if isinstance(w, tk.Listbox))
        assert listing.get(0, "end") == ("primera.png",)
        listing.selection_set(0)
        listing.event_generate("<<ListboxSelect>>")
        root.update()
        preview_frame = next(w for w in content.winfo_children() if isinstance(w, ttk.Frame))
        preview = next(w for w in preview_frame.winfo_children() if isinstance(w, ttk.Label))
        assert preview.cget("image")
        for geometry in ("720x500", "1000x700"):
            panel.geometry(geometry)
            root.update()
            assert preview.image.width() <= preview_frame.winfo_width()
            assert preview.image.height() <= preview_frame.winfo_height()
        image(captures / "segunda.png", 1)
        actions = [w for w in panel.winfo_children() if isinstance(w, ttk.Frame)][-1]
        next(w for w in actions.winfo_children()
             if isinstance(w, ttk.Button) and w.cget("text") == "Actualizar").invoke()
        assert listing.get(listing.curselection()[0]) == "primera.png"
        assert set(listing.get(0, "end")) == {"primera.png", "segunda.png"}
    finally:
        root.destroy()


def test_english_run_review_saves_result_and_report(tmp_path, monkeypatch):
    import tkinter as tk
    from tkinter import ttk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    monkeypatch.setattr("captotest.gui.messagebox.showinfo", lambda *args, **kwargs: None)
    settings = config()
    settings["evidence_dir"] = str(tmp_path / "evidence")
    save_config(switch_language(settings, "en", settings["aliases"]))
    try:
        app = App(root)
        run = app.store.start("case", "Example run", config())
        app.finish()
        review = next(w for w in root.winfo_children()
                      if isinstance(w, tk.Toplevel) and w.title() == "Review run")
        result = next(w for w in review.winfo_children() if isinstance(w, ttk.Combobox))
        assert "Passed" in result.cget("values")
        result.set("Passed")
        buttons = next(w for w in review.winfo_children() if isinstance(w, ttk.Frame)
                       and any(isinstance(c, ttk.Button) for c in w.winfo_children()))
        next(w for w in buttons.winfo_children()
             if isinstance(w, ttk.Button) and w.cget("text") == "HTML report only").invoke()
        folder, saved = app.store.get(run["id"])
        assert saved["result"] == "Passed"
        report = (folder / "Example run.html").read_text(encoding="utf-8")
        assert "Passed" in report and "Run details" in report
        assert app.store.active() is None
    finally:
        root.destroy()


@pytest.mark.parametrize("language", ["es", "en"])
def test_home_repeats_case_with_fresh_evidence(tmp_path, monkeypatch, language):
    import tkinter as tk
    from tkinter import ttk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(str(exc))
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    settings = config()
    settings["evidence_dir"] = str(tmp_path / "evidence")
    save_config(switch_language(settings, language, settings["aliases"]))
    opened = []
    monkeypatch.setattr("captotest.gui.os.startfile", opened.append)
    try:
        app = App(root)
        root.geometry("780x620")
        previous = app.store.start("case", "Login", dict(config(), system="Portal", environment="QA"))
        app.store.capture(finding=True, grabber=image)
        app.update_home()
        root.update_idletasks()
        assert app.run_actions.grid_info() and not app.idle_actions.grid_info()
        assert app.run_actions.winfo_width() >= app.run_actions.winfo_reqwidth()
        assert app.tr("one_finding") in app.findings.cget("text")
        app.pause_button.invoke()
        assert app.status.get() == app.tr("paused")
        assert app.capture_button.instate(["disabled"])
        app.pause_button.invoke()
        assert app.capture_button.instate(["!disabled"])
        folder, saved = app.store.finish("Pasado")
        app.update_home()
        assert app.idle_actions.grid_info() and not app.run_actions.grid_info()
        row = app.recent_card.winfo_children()[-1]
        buttons = {w.cget("text"): w for w in row.winfo_children() if isinstance(w, ttk.Button)}
        buttons[app.tr("open_folder")].invoke()
        assert opened == [str(folder)]
        buttons[app.tr("repeat")].invoke()
        assert app.start_name.get() == "Login"
        assert app.start_fields["system"].get() == "Portal"
        assert app.start_fields["environment"].get() == "QA"
        app.start_fields["environment"].set("Staging")
        app._save_start_dialog()
        current = app.store.active()
        assert current["id"] != previous["id"]
        assert current["profile"]["environment"] == "Staging"
        assert not current["captures"] and not current["findings"] and not current["result"]
        assert app.store.get(previous["id"])[1] == saved
    finally:
        root.destroy()


@pytest.mark.parametrize(("language", "title", "hint", "refresh"), [
    ("es", "Panel de capturas", "Selecciona una captura para verla aquí.", "Actualizar"),
    ("en", "Screenshot panel", "Select a screenshot to preview it.", "Refresh"),
])
def test_capture_panel_is_localized_and_responsive(tmp_path, monkeypatch, language, title, hint, refresh):
    import tkinter as tk
    import tkinter.font as tkfont
    from tkinter import ttk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    settings = config()
    settings["screenshots_dir"] = str(tmp_path / "captures")
    save_config(switch_language(settings, language, settings["aliases"]))
    try:
        app = App(root)
        app.screenshot_panel()
        window = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel) and w.title() == title)
        window.geometry("720x500")
        root.update()
        content = next(w for w in window.winfo_children() if isinstance(w, ttk.Frame))
        preview_frame = next(w for w in content.winfo_children() if isinstance(w, ttk.Frame))
        preview = next(w for w in preview_frame.winfo_children() if isinstance(w, ttk.Label))
        assert preview.cget("text") == hint
        actions = [w for w in window.winfo_children() if isinstance(w, ttk.Frame)][-1]
        assert any(w.cget("text") == refresh for w in actions.winfo_children() if isinstance(w, ttk.Button))
        assert all(w.winfo_x() >= 0 and w.winfo_x() + w.winfo_width() <= actions.winfo_width()
                   for w in actions.winfo_children())
        style = ttk.Style(root)
        for button in actions.winfo_children():
            font = tkfont.Font(root=root, font=style.lookup(button.cget("style"), "font"))
            assert font.measure(button.cget("text")) + 24 <= button.winfo_width()
    finally:
        root.destroy()


@pytest.mark.parametrize("kind", ["case", "defect", "document"])
def test_document_from_individual_images_preserves_active_run_and_originals(tmp_path, profile, kind):
    source = tmp_path / "captura.png"
    image(source, 1)
    original = source.read_bytes()
    store = Store(tmp_path / "state")
    active = store.start("case", "Ejecución activa", profile)
    folder, document = store.create_from_images(kind, "Documento", profile, [source])
    assert store.active()["id"] == active["id"]
    assert document["type"] == kind
    assert (folder / document["captures"][0]["file"]).read_bytes() == original
    assert source.read_bytes() == original
    assert store.get(document["id"])[1] == document
    assert all(path.is_file() for path in export(folder, document, "all"))


def test_document_rejects_invalid_image_before_creating_a_folder(tmp_path, profile):
    broken = tmp_path / "broken.png"
    broken.write_bytes(b"not an image")
    store = Store(tmp_path / "state")
    with pytest.raises(OSError):
        store.create_from_images("document", "Prueba", profile, [broken])
    assert not Path(profile["evidence_dir"]).exists()


def test_document_copy_failure_reports_partial_folder_and_preserves_original(tmp_path, profile, monkeypatch):
    source = tmp_path / "captura.png"
    image(source, 1)
    original = source.read_bytes()
    store = Store(tmp_path / "state")

    def fail_copy(*args):
        raise OSError("disco lleno")

    monkeypatch.setattr("captotest.storage.shutil.copyfile", fail_copy)
    with pytest.raises(OSError, match="carpeta parcial.*disco lleno"):
        store.create_from_images("document", "Prueba", profile, [source])
    assert source.read_bytes() == original
    assert store._state()["sessions"] == {}


def test_print_screen_choices_and_capture_after_start(tmp_path, monkeypatch):
    import tkinter as tk
    from tkinter import ttk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    calls = []
    try:
        app = App(root)
        monkeypatch.setattr(app, "capture", lambda: calls.append("capture"))
        monkeypatch.setattr(app, "screenshot_mode", lambda: calls.append("standalone"))
        settings = config()
        settings["evidence_dir"] = str(tmp_path / "evidence")
        save_config(settings)

        def choose(text):
            dialog = next(w for w in root.winfo_children()
                          if isinstance(w, tk.Toplevel) and w.title() == "Impr Pant")
            body = dialog.winfo_children()[0]
            next(w for w in body.winfo_children()
                 if isinstance(w, ttk.Button) and w.cget("text") == text).invoke()

        app.on_print_screen()
        choose("Captura independiente")
        assert calls == ["standalone"]
        app.on_print_screen()
        choose("Iniciar ejecución y capturar")
        app._close_start_dialog(app.start_dialog)
        assert not app.capture_after_start
        app.on_print_screen()
        choose("Iniciar ejecución y capturar")
        app.start_name.set("Prueba")
        app._save_start_dialog()
        root.after(500, root.quit)
        root.mainloop()
        assert calls == ["standalone", "capture"]
        app.on_print_screen()
        assert calls == ["standalone", "capture", "capture"]
    finally:
        root.destroy()


@pytest.mark.parametrize(("language", "panel_title", "create", "html_only", "result_title", "open_html", "open_dir"), [
    ("es", "Panel de capturas", "Generar documento con capturas", "Solo HTML", "Reporte generado", "Abrir HTML", "Abrir carpeta"),
    ("en", "Screenshot panel", "Create document from screenshots", "HTML only", "Report generated", "Open HTML", "Open folder"),
])
def test_panel_creates_html_document_from_selected_images(tmp_path, monkeypatch, language, panel_title, create,
                                                          html_only, result_title, open_html, open_dir):
    import tkinter as tk
    from tkinter import ttk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    opened = []
    errors = []
    monkeypatch.setattr("captotest.gui.os.startfile", lambda path: opened.append(path))
    monkeypatch.setattr("captotest.gui.messagebox.showerror",
                        lambda title, message, parent: errors.append(message))
    captures = tmp_path / "captures"
    captures.mkdir()
    image(captures / "primera.png", 1)
    settings = config()
    settings["screenshots_dir"] = str(captures)
    settings["evidence_dir"] = str(tmp_path / "evidence")
    save_config(switch_language(settings, language, settings["aliases"]))
    try:
        app = App(root)
        active = app.store.start("case", "Activa", settings)
        app.screenshot_panel()
        panel = next(w for w in root.winfo_children()
                     if isinstance(w, tk.Toplevel) and w.title() == panel_title)
        frames = [w for w in panel.winfo_children() if isinstance(w, ttk.Frame)]
        listing = next(w for w in frames[0].winfo_children() if isinstance(w, tk.Listbox))
        listing.selection_set(0)
        next(w for w in frames[-1].winfo_children()
             if isinstance(w, ttk.Button) and w.cget("text") == create).invoke()
        dialog = next(w for w in panel.winfo_children() if isinstance(w, tk.Toplevel))
        body = dialog.winfo_children()[0]
        create_button = next(w for w in body.winfo_children()
                             if isinstance(w, ttk.Button) and w.cget("text") == create)
        create_button.invoke()
        assert errors == [text("document_name_required", language)]
        next(w for w in body.winfo_children() if isinstance(w, ttk.Entry)).insert(0, "Mi documento")
        boxes = [w for w in body.winfo_children() if isinstance(w, ttk.Combobox)]
        boxes[1].set(html_only)
        create_button.invoke()
        result = next(w for w in panel.winfo_children()
                      if isinstance(w, tk.Toplevel) and w.title() == result_title)
        result_buttons = [w for w in result.winfo_children()[0].winfo_children() if isinstance(w, ttk.Button)]
        next(w for w in result_buttons if w.cget("text") == open_html).invoke()
        next(w for w in result_buttons if w.cget("text") == open_dir).invoke()
        assert opened[0].endswith("Mi documento.html")
        assert Path(opened[1]).is_dir()
        assert app.store.active()["id"] == active["id"]
        assert len(list((tmp_path / "evidence").glob("**\\Mi documento.html"))) == 1
        assert (captures / "primera.png").exists()
    finally:
        root.destroy()


def test_standalone_capture_to_document(tmp_path, monkeypatch, profile):
    import tkinter as tk
    from datetime import datetime
    from tkinter import ttk
    from unittest.mock import Mock
    from docx import Document

    def widgets(parent, kind):
        for child in parent.winfo_children():
            if isinstance(child, kind):
                yield child
            yield from widgets(child, kind)

    def click(parent, label):
        next(w for w in widgets(parent, ttk.Button) if w.cget("text") == label).invoke()
        assert not errors

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(str(exc))
    folder = tmp_path / "screenshots"
    save_config(dict(profile, screenshots_dir=str(folder), voice_tips=False))
    errors = []
    chooser = Mock(return_value="")
    monkeypatch.setattr("captotest.gui.filedialog.asksaveasfilename", chooser)
    monkeypatch.setattr("captotest.gui.messagebox.showerror", lambda title, msg, **kw: errors.append(msg))
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    monkeypatch.setattr("captotest.gui.datetime", Mock(now=lambda: datetime(2026, 1, 2, 3, 4, 5)))
    colors = iter(["red", "green", "blue", "yellow", "purple"])

    def capture(path, monitor):
        Image.new("RGB", (100, 60), next(colors)).save(path)

    try:
        app = App(root)
        monkeypatch.setattr(app, "grab_screen", capture)
        monkeypatch.setattr(app, "_capture_saved", lambda open_saved: None)
        app.settings()
        saving = next(w for w in widgets(root, ttk.Combobox) if "Guardado rápido" in w.cget("values"))
        saving.set("Guardado rápido")
        click(root, "Guardar")
        assert config()["screenshot_save_mode"] == "quick"
        app.screenshot_panel()
        panel = next(w for w in widgets(root, tk.Toplevel) if w.title() == "Panel de capturas")
        listing = next(widgets(panel, tk.Listbox))
        for count in range(1, 4):
            click(panel, "Nueva captura")
            assert listing.size() == count
        assert (folder / "Captura_20260102_030405_03.png").exists()
        listing.selection_set(0)
        original = (folder / listing.get(0)).read_bytes()
        monkeypatch.setattr("captotest.gui.simpledialog.askstring", lambda *args, **kw: "Confirmación")
        click(panel, "Cambiar nombre")
        assert (folder / "Confirmación.png").read_bytes() == original
        assert listing.get(listing.curselection()[0]) == "Confirmación.png"
        listing.selection_set(0, "end")
        click(panel, "Generar documento con capturas")
        dialog = next(widgets(panel, tk.Toplevel))
        next(widgets(dialog, ttk.Entry)).insert(0, "Recorrido")
        click(dialog, "Generar documento con capturas")
        output = next(Path(profile["evidence_dir"]).glob("*/Recorrido.docx"))
        assert len(Document(output).inline_shapes) == 3
        with ZipFile(output) as archive:
            assert {archive.read(p) for p in archive.namelist() if p.startswith("word/media/")} == {
                p.read_bytes() for p in folder.glob("*.png")
            }
        assert output.with_suffix(".pdf").is_file()
        assert output.with_suffix(".html").is_file()
        panel.destroy()

        save_config(dict(config(), screenshot_save_mode="review"))
        app.screenshot_mode()
        preview = next(widgets(root, tk.Toplevel))
        entry = next(widgets(preview, ttk.Entry))
        assert entry.get().endswith(".png")
        entry.delete(0, "end")
        entry.insert(0, "Revisión")
        click(preview, "Guardar PNG")
        assert (folder / "Revisión.png").is_file()
        chooser.assert_not_called()
        app.screenshot_mode()
        preview = next(widgets(root, tk.Toplevel))
        click(preview, "Guardar como…")
        chooser.assert_called_once()
        assert preview.winfo_exists()
        chooser.return_value = str(tmp_path / "otra.png")
        click(preview, "Guardar como…")
        assert (tmp_path / "otra.png").is_file()
    finally:
        root.destroy()


def test_panel_refreshes_and_edits_a_copy(tmp_path, monkeypatch):
    import tkinter as tk
    from tkinter import ttk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    captures = tmp_path / "captures"
    captures.mkdir()
    source = captures / "primera.png"
    image(source, 1)
    original = source.read_bytes()
    target = captures / "editada.png"
    monkeypatch.setattr("captotest.gui.filedialog.asksaveasfilename", lambda **kwargs: str(target))
    settings = config()
    settings["screenshots_dir"] = str(captures)
    save_config(settings)
    try:
        app = App(root)
        app.screenshot_panel()
        panel = next(w for w in root.winfo_children()
                     if isinstance(w, tk.Toplevel) and w.title() == "Panel de capturas")
        frames = [w for w in panel.winfo_children() if isinstance(w, ttk.Frame)]
        listing = next(w for w in frames[0].winfo_children() if isinstance(w, tk.Listbox))
        actions = frames[-1]
        listing.selection_set(0)
        image(captures / "segunda.png", 1)
        next(w for w in actions.winfo_children()
             if isinstance(w, ttk.Button) and w.cget("text") == "Actualizar").invoke()
        assert listing.get(listing.curselection()[0]) == source.name
        assert "2 captura" in next(w.cget("text") for w in panel.winfo_children()
                                    if isinstance(w, ttk.Label) and "Actualizado:" in w.cget("text"))
        next(w for w in actions.winfo_children()
             if isinstance(w, ttk.Button) and w.cget("text") == "Editar captura").invoke()
        app.image_editor.edit("rectangle", (10, 10), (40, 40))
        app.image_editor.save()
        assert target.exists() and target.read_bytes() != original
        assert source.read_bytes() == original
        assert target.name in listing.get(0, "end")
    finally:
        root.destroy()


def test_open_evidence_starts_in_configured_folder(tmp_path, monkeypatch):
    from types import SimpleNamespace

    calls = []
    monkeypatch.setattr("captotest.gui.config", lambda: {"evidence_dir": str(tmp_path)})
    monkeypatch.setattr("captotest.gui.filedialog.askopenfilename", lambda **kwargs: calls.append(kwargs) or "")
    App.open_session(SimpleNamespace(tr=text))
    assert calls[0]["initialdir"] == str(tmp_path)


def test_menu_buttons_have_postable_menus(tmp_path, monkeypatch):
    import tkinter as tk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    try:
        App(root)
        menubar = root.winfo_children()[0]
        buttons = [w for w in menubar.winfo_children() if isinstance(w, tk.Menubutton)]
        assert len(buttons) == 4
        for button in buttons:
            assert not button.cget("indicatoron")
            assert str(button.cget("menu")).startswith(str(button) + ".")
    finally:
        root.destroy()


def test_defect_form_saves_separate_criticality_and_colored_reports(tmp_path, monkeypatch):
    import tkinter as tk
    from tkinter import ttk
    from docx import Document

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    monkeypatch.setattr("captotest.gui.messagebox.showinfo", lambda *args, **kwargs: None)
    settings = config()
    settings["evidence_dir"] = str(tmp_path / "evidence")
    try:
        app = App(root)
        app.store.start("case", "Caso", settings)
        app.store.capture(finding=True, grabber=image)
        app.finish()
        review = next(w for w in root.winfo_children()
                      if isinstance(w, tk.Toplevel) and w.title() == "Revisión de la ejecución")
        buttons = [w for frame in review.winfo_children() for w in frame.winfo_children()
                   if isinstance(w, ttk.Button)]
        next(w for w in buttons if w.cget("text") == "Crear defecto de hallazgo").invoke()
        dialog = next(w for w in review.winfo_children() if isinstance(w, tk.Toplevel))
        body = dialog.winfo_children()[0]
        entries = [w for w in body.winfo_children() if type(w) is ttk.Entry]
        entries[1].insert(0, "Fallo")
        entries[2].insert(0, "P1")
        texts = [w for w in body.winfo_children() if isinstance(w, tk.Text)]
        texts[0].insert("1.0", "Primera línea\nSegunda línea")
        texts[1].insert("1.0", "Resultado real")
        boxes = [w for w in body.winfo_children() if isinstance(w, ttk.Combobox)]
        boxes[1].set("Alta")
        boxes[2].set("Crítica")
        button_frame = next(w for w in body.winfo_children() if isinstance(w, ttk.Frame))
        next(w for w in button_frame.winfo_children() if w.cget("text") == "Guardar defecto").invoke()
        state = app.store._state()
        defect_id = next(key for key in state["sessions"] if key != state["active"])
        folder, defect = app.store.get(defect_id)
        assert (defect["severity"], defect["criticality"], defect["priority"]) == ("Alta", "Crítica", "P1")
        assert defect["expected"] == "Primera línea\nSegunda línea"
        docx, pdf, html = export(folder, defect, "all")
        table = Document(str(docx)).tables[0]
        assert "D6E8FA" in table._tbl.xml
        assert "Criticidad" in html.read_text(encoding="utf-8")
        assert pdf.stat().st_size > 0
    finally:
        root.destroy()


def test_first_capture_remembers_monitor_only_after_success(tmp_path, monkeypatch):
    import tkinter as tk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    monkeypatch.setattr("captotest.gui.simpledialog.askinteger", lambda *args, **kwargs: 2)
    monkeypatch.setattr("captotest.gui.messagebox.showinfo", lambda *args, **kwargs: None)
    settings = config()
    settings["evidence_dir"] = str(tmp_path / "evidence")
    save_config(settings)
    try:
        app = App(root)
        monkeypatch.setattr(app, "_capture_saved", lambda open_saved: None)

        def fail_capture(*args):
            raise ValueError("Monitor no disponible")

        monkeypatch.setattr(app, "grab_screen", fail_capture)
        with pytest.raises(ValueError, match="Monitor no disponible"):
            app.first_capture()
        assert config()["monitor"] == 1
        monkeypatch.setattr(app, "grab_screen", image)
        app.first_capture()
        assert config()["monitor"] == 2
        assert len(list((tmp_path / "evidence").glob("**\\*.png"))) == 1
    finally:
        root.destroy()


def test_review_reserves_space_for_all_buttons(tmp_path, monkeypatch):
    import tkinter as tk
    from tkinter import ttk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    settings = config()
    settings["evidence_dir"] = str(tmp_path / "evidence")
    try:
        app = App(root)
        app.store.start("case", "Prueba", settings)
        for _ in range(20):
            app.store.capture(grabber=image)
        app.finish()
        root.update()
        review = next(w for w in root.winfo_children()
                      if isinstance(w, tk.Toplevel) and w.title() == "Revisión de la ejecución")
        buttons = [w for frame in review.winfo_children() for w in frame.winfo_children()
                   if isinstance(w, ttk.Button)]
        assert len(buttons) == 5
        assert all(w.winfo_height() > 1 and
                   w.winfo_rooty() + w.winfo_height() <= review.winfo_rooty() + review.winfo_height()
                   for w in buttons)
    finally:
        root.destroy()


def test_capture_confirmation_is_visual_and_requests_audio(tmp_path, monkeypatch):
    import tkinter as tk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    calls = []

    class Process:
        returncode = 0

        def poll(self):
            return 0

        def communicate(self):
            return (None, b"")

    def speak(command, **kwargs):
        calls.append(command)
        return Process()

    monkeypatch.setattr("captotest.gui.subprocess.Popen", speak)
    try:
        app = App(root)
        opened = []
        app._capture_saved(lambda: opened.append(True))
        root.update()
        assert app.capture_notice.winfo_exists()
        assert "Captura guardada" in app.capture_notice.winfo_children()[0].cget("text")
        assert "Captura guardada" in calls[0][-1]
        app.open_capture.invoke()
        assert opened == [True]
        assert app.capture_notice is None
    finally:
        root.destroy()


def test_capture_deduplicates_event_not_identical_images(tmp_path, profile):
    store = Store(tmp_path / "state")
    store.start("case", "Prueba", profile)
    first = store.capture(event_id="one", grabber=image)
    assert store.capture(event_id="one", grabber=image)["id"] == first["id"]
    store.capture(event_id="two", grabber=image)
    assert len(store.get()[1]["captures"]) == 2


def test_finding_references_previous_and_new_capture(tmp_path, profile):
    store = Store(tmp_path / "state")
    store.start("case", "Prueba", profile)
    previous = store.capture(grabber=image)
    error = store.capture("Error", finding=True, grabber=image)
    finding = store.get()[1]["findings"][0]
    assert finding["previous_capture_id"] == previous["id"]
    assert finding["capture_id"] == error["id"]
    defect = store.create_defect(finding["id"], [previous["id"], error["id"]], "Error",
                                 "Acepta", "Rechaza", "Alta", "Alta")
    folder, saved = store.get(defect["id"])
    case = store.get()[1]
    assert saved["origin"] == {"session_id": case["id"], "finding_id": finding["id"]}
    assert case["linked_defects"] == [defect["id"]]
    assert [c["source_capture_id"] for c in saved["captures"]] == [previous["id"], error["id"]]
    assert all((folder / c["file"]).is_file() for c in saved["captures"])


def test_shared_store_and_description(tmp_path, profile):
    gui, cli = Store(tmp_path / "state"), Store(tmp_path / "state")
    gui.start("case", "Prueba", profile)
    capture = cli.capture(grabber=image)
    gui.describe(capture["id"], "el botón Finalizar no responde")
    assert cli.get()[1]["captures"][0]["description"] == "el botón Finalizar no responde"
    assert cli.active()


def test_alias_conflict_and_exact_voice_match(profile):
    profile["aliases"]["finish"].append("Captura")
    with pytest.raises(ValueError, match="compartida"):
        validate_config(profile)
    assert action_for("el botón finalizar no responde", profile["aliases"]) is None


def test_main_screen_opens_and_saves_voice_aliases(tmp_path, monkeypatch):
    import tkinter as tk
    from tkinter import ttk

    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from descendants(child)

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    try:
        App(root)
        root.update_idletasks()
        menu = next(widget for widget in descendants(root) if isinstance(widget, tk.Menu)
                    and "Editar comandos de voz" in widget.entrycget(0, "label"))
        assert menu.index("Probar micrófono") is not None
        menu.invoke(0)
        root.update_idletasks()
        window = next(widget for widget in root.winfo_children()
                      if isinstance(widget, tk.Toplevel) and widget.title() == "Configuración")
        notebook = next(widget for widget in descendants(window) if isinstance(widget, ttk.Notebook))
        voice_tab = notebook.nametowidget(notebook.select())
        assert notebook.tab(voice_tab, "text") == "Voz"
        row = next(widget for widget in descendants(voice_tab) if isinstance(widget, ttk.Frame)
                   and any(isinstance(child, ttk.Label) and child.cget("text") == "Capturar pantalla"
                           for child in widget.winfo_children()))
        entry = next(widget for widget in row.winfo_children() if isinstance(widget, ttk.Entry))
        entry.delete(0, "end")
        entry.insert(0, "perico")
        next(widget for widget in descendants(window)
             if isinstance(widget, ttk.Button) and widget.cget("text") == "Guardar").invoke()
        assert config()["aliases"]["capture"] == ["perico"]
        app = App(root)
        root.update_idletasks()
        app.settings("reports")
        root.update_idletasks()
        window = [widget for widget in root.winfo_children()
                  if isinstance(widget, tk.Toplevel) and widget.title() == "Configuración"][-1]
        notebook = next(widget for widget in descendants(window) if isinstance(widget, ttk.Notebook))
        assert notebook.tab(notebook.select(), "text") == "Reportes"
        entries = [widget for widget in descendants(notebook.nametowidget(notebook.select()))
                   if isinstance(widget, ttk.Entry)]
        entries[0].delete(0, "end")
        entries[0].insert(0, "Cabecera {name}")
        next(widget for widget in descendants(window)
             if isinstance(widget, ttk.Button) and widget.cget("text") == "Guardar").invoke()
        assert config()["report_header"] == "Cabecera {name}"
        root.deiconify()
        root.update()
        root.iconify()
        root.update()
        app._show_chip()
        assert app.chip.state() == "normal"
        app.restore()
        assert app.chip.state() == "withdrawn"
    finally:
        root.destroy()


def test_ui_theme_defaults_for_legacy_config_and_round_trips(profile):
    profile.pop("ui_theme")
    save_config(profile)
    assert config()["ui_theme"] == "auto"
    updated = config()
    updated["ui_theme"] = "dark"
    save_config(updated)
    assert config()["ui_theme"] == "dark"
    assert read_json(resources() / "config.example.json")["ui_theme"] == "auto"
    with pytest.raises(ValueError, match="tema de la interfaz"):
        validate_config({**updated, "ui_theme": "purple"})


def test_main_catalog_has_translations_with_matching_placeholders():
    from string import Formatter
    from captotest.i18n import TEXTS

    def fields(value):
        return {name for _, name, _, _ in Formatter().parse(value) if name is not None}

    for spanish, english in TEXTS.values():
        assert spanish and english
        assert fields(spanish) == fields(english)


def test_design_text_and_action_colors_meet_contrast():
    from captotest.design import DARK, LIGHT

    def luminance(color):
        rgb = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
        linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in rgb]
        return sum(weight * value for weight, value in zip((0.2126, 0.7152, 0.0722), linear))

    def contrast(foreground, background):
        high, low = sorted((luminance(foreground), luminance(background)), reverse=True)
        return (high + 0.05) / (low + 0.05)

    for palette in (LIGHT, DARK):
        for foreground, background in (("ink", "bg"), ("ink", "card"), ("muted", "card"),
                                       ("accent", "card"), ("ink", "soft")):
            assert contrast(palette[foreground], palette[background]) >= 4.5
        for background in ("brand", "green", "amber", "navy"):
            assert contrast("#ffffff", palette[background]) >= 4.5


@pytest.mark.parametrize(("language", "modes", "editing", "theme"), [
    ("es", ("Guiado", "Reunión"), ("Sin edición", "Manual"), "dark"),
    ("en", ("Guided", "Meeting"), ("No editing", "Manual"), "light"),
])
def test_capture_settings_selectors(tmp_path, monkeypatch, profile, language, modes, editing, theme):
    import tkinter as tk
    from tkinter import ttk

    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from descendants(child)

    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    profile = switch_language(profile, language, profile["aliases"])
    save_config(dict(profile, mode="guided", capture_edit_mode="voice", ui_theme=theme))
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(str(exc))
    root.withdraw()
    try:
        app = App(root)
        for index in (0, 1):
            app.settings()
            widgets = list(descendants(root))
            boxes = {tuple(w.cget("values")): w for w in widgets if isinstance(w, ttk.Combobox)}
            mode, editor = boxes[modes], boxes[editing]
            saving = boxes[(app.tr("review_save"), app.tr("quick_save"))]
            assert saving.current() == index
            saving.current(1 - index)
            assert mode.instate(["readonly"]) and editor.instate(["readonly"])
            assert (mode.get(), editor.get()) == (modes[index], editing[1 - index])
            mode.current(1 - index)
            editor.current(index)
            next(w for w in widgets if isinstance(w, ttk.Button) and w.cget("text") == app.tr("save")).invoke()
            saved = config()
            assert saved["mode"] == ("meeting", "guided")[index]
            assert saved["capture_edit_mode"] == ("none", "manual")[index]
            assert saved["screenshot_save_mode"] == ("quick", "review")[index]
    finally:
        root.destroy()


def test_theme_settings_persist_and_follow_system(tmp_path, monkeypatch):
    import tkinter as tk
    from tkinter import ttk
    from captotest.design import DARK, LIGHT

    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from descendants(child)

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    current = ["light"]
    monkeypatch.setattr("captotest.design.system_theme", lambda: current[0])
    try:
        app = App(root)
        assert root.cget("background") == LIGHT["bg"]
        app.settings()
        window = next(widget for widget in root.winfo_children()
                      if isinstance(widget, tk.Toplevel) and widget.title() == "Configuración")
        theme = next(widget for widget in descendants(window) if isinstance(widget, ttk.Combobox)
                     and "Oscuro" in widget.cget("values"))
        theme.set("Oscuro")
        next(widget for widget in descendants(window)
             if isinstance(widget, ttk.Button) and widget.cget("text") == "Guardar").invoke()
        assert config()["ui_theme"] == "dark"
        assert root.cget("background") == DARK["bg"]
        app.ui_theme = "auto"
        app.current_theme = "dark"
        app.check_system_theme()
        assert root.cget("background") == LIGHT["bg"]
        current[0] = "dark"
        app.check_system_theme()
        assert root.cget("background") == DARK["bg"]
    finally:
        root.destroy()


def test_main_screen_uses_selected_language(tmp_path, monkeypatch):
    import tkinter as tk
    from tkinter import ttk

    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from descendants(child)

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    settings = config()
    settings = switch_language(settings, "en", settings["aliases"])
    save_config(settings)
    try:
        app = App(root)
        labels = [widget.cget("text") for widget in descendants(root) if isinstance(widget, ttk.Button)]
        assert "▶  Start run" in labels
        assert "Waiting" in app.status.get()
        assert "Take screenshot" in labels
        app.settings()
        window = next(widget for widget in root.winfo_children()
                      if isinstance(widget, tk.Toplevel) and widget.title() == "Settings")
        notebook = next(widget for widget in descendants(window) if isinstance(widget, ttk.Notebook))
        assert notebook.tab(notebook.select(), "text") == "Profile"
        assert any(isinstance(widget, ttk.Button) and widget.cget("text") == "Save"
                   for widget in descendants(window))
    finally:
        root.destroy()


@pytest.mark.parametrize(("language", "title", "repository", "contribute", "donate", "tagline", "error"), [
    ("es", "Acerca de CaptoTest", "Repositorio oficial", "Cómo colaborar", "Apoyar el desarrollo mediante PayPal",
     "Creado por testers para testers.", "No se pudo abrir el enlace"),
    ("en", "About CaptoTest", "Official repository", "How to contribute", "Support development via PayPal",
     "Created by testers for testers.", "Could not open the link"),
])
def test_about_menu_displays_credits_and_opens_links(tmp_path, monkeypatch, language, title, repository, contribute,
                                                    donate, tagline, error):
    import tkinter as tk
    from tkinter import ttk

    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from descendants(child)

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    settings = config()
    save_config(switch_language(settings, language, settings["aliases"]))
    opened = []
    monkeypatch.setattr("captotest.gui.webbrowser.open", lambda url: opened.append(url) or True)
    try:
        App(root)
        menu_button = [widget for widget in root.winfo_children()[0].winfo_children()
                       if isinstance(widget, tk.Menubutton)][-1]
        menu = menu_button.nametowidget(menu_button.cget("menu"))
        menu.invoke(menu.index("end"))
        window = next(widget for widget in root.winfo_children()
                      if isinstance(widget, tk.Toplevel) and widget.title() == title)
        labels = [widget.cget("text") for widget in descendants(window) if isinstance(widget, ttk.Label)]
        assert "Jessica Esquivel Betancourt" in labels
        assert tagline in labels
        assert any("1.0.0" in label for label in labels)
        from captotest import build_commit
        assert f"Commit {build_commit()}" in labels
        for button in (repository, contribute, donate):
            next(widget for widget in descendants(window)
                 if isinstance(widget, ttk.Button) and widget.cget("text") == button).invoke()
        assert opened == ["https://github.com/jessi0540/CaptoTest",
                          "https://github.com/jessi0540/CaptoTest/blob/main/CONTRIBUTING.md",
                          "https://paypal.me/jessi0540"]
        errors = []
        monkeypatch.setattr("captotest.gui.webbrowser.open", lambda url: False)
        monkeypatch.setattr("captotest.gui.messagebox.showerror",
                            lambda title, message, parent: errors.append(message))
        next(widget for widget in descendants(window)
             if isinstance(widget, ttk.Button) and widget.cget("text") == donate).invoke()
        assert len(errors) == 1
        assert error in errors[0] and "https://paypal.me/jessi0540" in errors[0]
    finally:
        root.destroy()


def test_existing_custom_report_footer_is_preserved(profile):
    profile["report_footer"] = "by JEB | {project}"
    save_config(profile)
    assert config()["report_footer"] == "by JEB | {project}"
    assert read_json(resources() / "config.example.json")["report_footer"] == "CaptoTest | {project}"


@pytest.mark.parametrize("language", ["es", "en"])
def test_first_launch_persists_language_and_does_not_prompt_again(monkeypatch, language):
    import captotest.gui as gui

    calls = []

    class Root:
        def withdraw(self):
            pass

        def deiconify(self):
            pass

        def mainloop(self):
            pass

    monkeypatch.setattr(gui.tk, "Tk", Root)
    monkeypatch.setattr(gui, "App", lambda root: calls.append("app"))
    monkeypatch.setattr(gui, "choose_initial_language", lambda root: calls.append("choose") or language)
    gui.launch()
    gui.launch()

    assert calls == ["choose", "app", "app"]
    assert config()["language"] == language
    expected = ["capture", "take screenshot"] if language == "en" else ["captura", "captura pantalla"]
    assert config()["aliases"]["capture"] == expected


@pytest.mark.parametrize(("label", "language"), [("Español", "es"), ("English", "en")])
def test_initial_language_dialog_is_visible_and_selectable(label, language):
    import tkinter as tk
    from tkinter import ttk
    from captotest.gui import choose_initial_language

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    observed = {}

    def select():
        dialog = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel))
        observed["visible"] = bool(dialog.winfo_viewable())
        frame = dialog.winfo_children()[0]
        button = next(w for w in frame.winfo_children() if isinstance(w, ttk.Button) and w.cget("text") == label)
        button.invoke()

    root.after(100, select)
    try:
        assert choose_initial_language(root) == language
        assert observed["visible"]
    finally:
        root.destroy()


def test_cancel_first_language_selection_does_not_create_config(monkeypatch):
    import captotest.gui as gui

    class Root:
        def withdraw(self):
            pass

        def destroy(self):
            pass

    monkeypatch.setattr(gui.tk, "Tk", Root)
    monkeypatch.setattr(gui, "choose_initial_language", lambda root: "")
    monkeypatch.setattr(gui, "App", lambda root: pytest.fail("App opened after cancellation"))
    gui.launch()
    assert not (gui.user_dir() / "config.json").exists()


def test_first_launch_preserves_existing_backup(monkeypatch, tmp_path):
    import captotest.gui as gui

    backup = gui.user_dir() / "config.last-good.json"
    backup.parent.mkdir(parents=True)
    backup.write_text('{"saved": "data"}', encoding="utf-8")

    class Root:
        def withdraw(self):
            pass

        def deiconify(self):
            pass

        def mainloop(self):
            pass

    monkeypatch.setattr(gui.tk, "Tk", Root)
    monkeypatch.setattr(gui, "choose_initial_language", lambda root: pytest.fail("Existing backup was ignored"))
    monkeypatch.setattr(gui, "App", lambda root: None)
    gui.launch()
    assert backup.read_text(encoding="utf-8") == '{"saved": "data"}'
    assert not (gui.user_dir() / "config.json").exists()


def test_language_selector_keeps_aliases_for_each_language(tmp_path, monkeypatch):
    import tkinter as tk
    from tkinter import ttk

    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from descendants(child)

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    monkeypatch.setattr("captotest.gui.messagebox.showinfo", lambda *args, **kwargs: None)
    try:
        initial = config()
        initial["aliases"]["capture"] = ["mi captura"]
        save_config(initial)
        app = App(root)
        app.settings()
        window = next(widget for widget in root.winfo_children()
                      if isinstance(widget, tk.Toplevel) and widget.title() == "Configuración")
        selector = next(widget for widget in descendants(window)
                        if isinstance(widget, ttk.Combobox) and "Español" in widget.cget("values"))
        selector.set("English")
        next(widget for widget in descendants(window)
             if isinstance(widget, ttk.Button) and widget.cget("text") == "Guardar").invoke()
        assert config()["language"] == "en"
        assert config()["aliases"]["capture"] == ["capture", "take screenshot"]
        assert config()["aliases_by_language"]["es"]["capture"] == ["mi captura"]
        assert read_json(tmp_path / "config.json")["language"] == "en"
    finally:
        root.destroy()


@pytest.mark.parametrize(("initial_language", "selection", "settings_title", "save_label", "notice"), [
    ("es", "English", "Configuración", "Guardar",
     "Language saved. Restart CaptoTest to apply the language."),
    ("en", "Español", "Settings", "Save",
     "Idioma guardado. Reinicia CaptoTest para aplicar el idioma."),
])
def test_language_selector_shows_restart_notice(tmp_path, monkeypatch, initial_language, selection,
                                                settings_title, save_label, notice):
    import tkinter as tk
    from tkinter import ttk

    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from descendants(child)

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("captotest.storage.user_dir", lambda: tmp_path)
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    messages = []
    monkeypatch.setattr("captotest.gui.messagebox.showinfo",
                        lambda title, message, **kwargs: messages.append(message))
    settings = config()
    save_config(switch_language(settings, initial_language, settings["aliases"]))
    try:
        app = App(root)
        app.settings()
        window = next(widget for widget in root.winfo_children()
                      if isinstance(widget, tk.Toplevel) and widget.title() == settings_title)
        selector = next(widget for widget in descendants(window)
                        if isinstance(widget, ttk.Combobox) and "Español" in widget.cget("values"))
        selector.set(selection)
        next(widget for widget in descendants(window)
             if isinstance(widget, ttk.Button) and widget.cget("text") == save_label).invoke()
        assert messages == [notice]
    finally:
        root.destroy()


def test_gui_passes_selected_language_to_voice(monkeypatch, profile):
    from unittest.mock import Mock
    class Variable:
        def set(self, value):
            self.value = value

    class FakeVoice:
        thread = None

        def __init__(self, model, on_text, on_error, on_status, language):
            self.language = language

        def start(self):
            pass

    class FakeApp:
        voice_running = App.voice_running
        mic_button = Mock()
        tr = staticmethod(text)
        voice = None
        root = None
        mic_status = Variable()

    profile["language"] = "en"
    monkeypatch.setattr("captotest.gui.config", lambda: profile)
    monkeypatch.setattr("captotest.gui.Voice", FakeVoice)
    app = FakeApp()
    App.toggle_voice(app)
    assert app.voice.language == "en"


def test_voice_uses_bundled_default_without_configuration(tmp_path, monkeypatch):
    model = tmp_path / "models" / voice.MODEL_NAME
    (model / "am").mkdir(parents=True)
    (model / "conf").mkdir()
    (model / "am" / "final.mdl").write_bytes(b"model")
    (model / "conf" / "model.conf").write_text("model", encoding="utf-8")
    monkeypatch.setattr(voice, "resources", lambda: tmp_path)
    monkeypatch.setattr(voice, "user_dir", lambda: (_ for _ in ()).throw(AssertionError("unexpected download")))
    assert voice.ensure_voice_model() == model


def test_voice_selects_bundled_model_by_language(tmp_path, monkeypatch):
    models = {}
    for language, (name, _) in voice.MODELS.items():
        path = tmp_path / "models" / name
        (path / "am").mkdir(parents=True)
        (path / "conf").mkdir()
        (path / "am" / "final.mdl").write_bytes(b"model")
        (path / "conf" / "model.conf").write_text("model", encoding="utf-8")
        models[language] = path
    monkeypatch.setattr(voice, "resources", lambda: tmp_path)
    assert voice.ensure_voice_model(language="en") == models["en"]
    assert voice.ensure_voice_model(language="es") == models["es"]
    with pytest.raises(ValueError, match="Idioma"):
        voice.ensure_voice_model(language="fr")


def test_voice_can_start_without_a_configured_model(monkeypatch):
    ready = threading.Event()
    microphone = voice.Voice("", lambda text: None, lambda error: None)
    monkeypatch.setattr(microphone, "_run", ready.set)
    microphone.start()
    assert ready.wait(timeout=2)


def test_manifest_uses_relative_image_paths(tmp_path, profile):
    store = Store(tmp_path / "state")
    store.start("case", "Caso", profile)
    item = store.capture(grabber=image)
    folder, session = store.get()
    assert not item["file"].startswith(str(folder))
    assert json.loads((folder / "session.json").read_text(encoding="utf-8")) == session


def test_voice_description_does_not_dispatch_commands(monkeypatch, profile):
    class Variable:
        def __init__(self):
            self.value = ""

        def get(self):
            return self.value

        def set(self, value):
            self.value = value

    class FakeApp:
        tr = staticmethod(text)
        pending_capture = Variable()
        mic_status = Variable()
        start_dialog = None
        pending_description_close = None

    monkeypatch.setattr("captotest.gui.config", lambda: profile)

    app = FakeApp()
    App.on_voice(app, "el botón finalizar no responde")
    assert app.pending_capture.get() == "el botón finalizar no responde"


def test_spoken_capture_confirmation_is_not_dictated(monkeypatch, profile):
    class Variable:
        def __init__(self):
            self.value = ""

        def get(self):
            return self.value

        def set(self, value):
            self.value = value

    class FakeApp:
        tr = staticmethod(text)
        pending_capture = Variable()
        mic_status = Variable()
        start_dialog = None
        pending_description_close = None
        capture_audio_count = 1
        capture_audio_until = 0

    monkeypatch.setattr("captotest.gui.config", lambda: profile)
    app = FakeApp()
    App.on_voice(app, "captura guardada")
    assert app.pending_capture.get() == ""
    app.capture_audio_count = 0
    App.on_voice(app, "Nota específica")
    assert app.pending_capture.get() == "Nota específica"


def test_voice_can_start_run_by_dictating_name(monkeypatch, profile):
    class Variable:
        def __init__(self, value=""):
            self.value = value

        def get(self):
            return self.value

        def set(self, value):
            self.value = value

    class Dialog:
        def winfo_exists(self):
            return True

    class FakeApp:
        tr = staticmethod(text)
        def __init__(self):
            self.mic_status = Variable()
            self.start_dialog = Dialog()
            self.start_type = Variable("case")
            self.start_name = Variable()
            self.pending_capture = None
            self.saved = False

        def _save_start_dialog(self):
            self.saved = True

    monkeypatch.setattr("captotest.gui.config", lambda: profile)
    app = FakeApp()
    App.on_voice(app, "defecto")
    App.on_voice(app, "CPA Jess Esquivel")
    assert app.start_type.get() == "defect"
    assert app.start_name.get() == "CPA Jess Esquivel"
    App.on_voice(app, "guardar ejecución")
    assert app.saved is True


def test_start_voice_command_opens_new_run_form(monkeypatch, profile):
    class Variable:
        def set(self, value):
            self.value = value

    class FakeApp:
        tr = staticmethod(text)
        def __init__(self):
            self.mic_status = Variable()
            self.start_dialog = None
            self.pending_capture = None
            self.started = False

        def safe(self, callback):
            callback()

        def start(self):
            self.started = True

    monkeypatch.setattr("captotest.gui.config", lambda: profile)
    app = FakeApp()
    App.on_voice(app, "iniciar ejecución")
    assert app.started is True


@pytest.mark.parametrize("phrase", ["guardar descripción", "guardar"])
def test_voice_commands_close_description_and_finish(monkeypatch, profile, phrase):
    class Variable:
        def __init__(self, value=""):
            self.value = value

        def get(self):
            return self.value

        def set(self, value):
            self.value = value

    class FakeApp:
        tr = staticmethod(text)
        start_dialog = None

        def __init__(self):
            self.mic_status = Variable()
            self.pending_capture = Variable("nota dictada")
            self.pending_voice_action = None
            self.closed_with = None

        def close_description(self, save):
            self.closed_with = save
            self.pending_capture = None

    monkeypatch.setattr("captotest.gui.config", lambda: profile)
    app = FakeApp()
    app.pending_description_close = app.close_description
    App.on_voice(app, phrase)
    assert app.closed_with is True

    app.pending_capture = Variable("última nota")
    app.closed_with = None
    App.on_voice(app, "finalizar")
    assert app.closed_with is True
    assert app.pending_voice_action == "finish"


@pytest.mark.parametrize("name", ["caso-renovacion", "defecto-renovacion"])
def test_example_reports_have_content_and_images(name):
    examples = Path(__file__).resolve().parent.parent / "examples" / "CaptoTest-reports"
    with ZipFile(examples / f"{name}.docx") as document:
        xml = "".join(document.read(path).decode("utf-8") for path in document.namelist()
                      if path.startswith("word/") and path.endswith(".xml"))
        assert "Renovacion" in xml
        assert "CaptoTest" in xml
        assert "by JEB" not in xml
        assert "JEB TestTrace" not in xml
        assert len([n for n in document.namelist() if n.startswith("word/media/")]) == 2
    pdf = (examples / f"{name}.pdf").read_bytes()
    assert pdf.startswith(b"%PDF-")
    assert b"/Subtype /Image" in pdf


def test_offline_manual_local_assets_exist():
    class Links(HTMLParser):
        def __init__(self):
            super().__init__()
            self.paths = []

        def handle_starttag(self, tag, attrs):
            for name, value in attrs:
                if name in ("href", "src") and value:
                    self.paths.append(value)

    manual = Path(__file__).resolve().parent.parent / "docs" / "html"
    for page in (manual / "index.html", manual / "es" / "index.html", manual / "en" / "index.html"):
        parser = Links()
        parser.feed(page.read_text(encoding="utf-8"))
        for link in parser.paths:
            parsed = urlsplit(link)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            assert (page.parent / unquote(parsed.path)).exists(), (page.name, link)


def test_manuals_are_not_mixed():
    manual = Path(__file__).resolve().parent.parent / "docs" / "manual"
    spanish = (manual / "es" / "index.md").read_text(encoding="utf-8")
    english = (manual / "en" / "index.md").read_text(encoding="utf-8")
    assert "Getting started" not in spanish and "quick reference" not in spanish
    assert "Primeros pasos" not in english and "Limitaciones" not in english


def test_html_report_supports_dark_theme(tmp_path, profile, monkeypatch):
    monkeypatch.setattr("captotest.reports.config", lambda: {"report_theme": "dark"})
    store = Store(tmp_path / "state")
    store.start("case", "Caso oscuro", profile)
    store.capture("Evidencia", grabber=image)
    folder, session = store.finish("Pasado")
    html = export(folder, session, "html")[0].read_text(encoding="utf-8")
    assert 'data-theme="dark"' in html and 'id="theme"' in html and "@@" not in html
