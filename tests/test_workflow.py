import json
import re
import threading
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

import pytest
from PIL import Image

from testtrace.reports import export
from testtrace.config_translation import decode_config, encode_config, switch_language
from testtrace.gui import App
from testtrace.storage import (
    Store, config, default_evidence_dir, read_json, resources, save_config, validate_config,
)
from testtrace import voice
from testtrace.voice import action_for


@pytest.fixture(autouse=True)
def isolate_user_data(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "localappdata"))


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
    import testtrace.storage as storage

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


@pytest.mark.parametrize(("name", "expected"), [("CON", "_CON"), ("..", "ejecucion")])
def test_report_filename_handles_windows_reserved_names(tmp_path, profile, name, expected):
    store = Store(tmp_path / "state")
    store.start("case", name, profile)
    folder, session = store.finish("Pasado")
    path, = export(folder, session, "html")
    assert path.name == f"{expected}.html"


def test_default_evidence_folder_uses_documents_location(monkeypatch, tmp_path):
    monkeypatch.setattr("testtrace.storage.documents_dir", lambda: tmp_path / "Documents")
    assert default_evidence_dir() == tmp_path / "Documents" / "TestTrace" / "Evidencias"


def test_legacy_config_is_migrated_and_backed_up(tmp_path, monkeypatch, profile):
    monkeypatch.setattr("testtrace.storage.user_dir", lambda: tmp_path)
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
    monkeypatch.setattr("testtrace.storage.user_dir", lambda: tmp_path)
    path = tmp_path / "config.json"
    profile["folder_pattern"] = "{date}_{name}_{number}"
    path.write_text(json.dumps(profile), encoding="utf-8")
    assert config()["folder_pattern"] == "{name}_{date}_{time}"
    profile["folder_pattern"] = "{name}-{number}"
    path.write_text(json.dumps(profile), encoding="utf-8")
    assert config()["folder_pattern"] == "{name}-{number}"


def test_alias_migration_keeps_custom_phrases_and_adds_editor_commands(tmp_path, monkeypatch, profile):
    monkeypatch.setattr("testtrace.storage.user_dir", lambda: tmp_path)
    profile["voice_aliases_version"] = 2
    profile["aliases"]["capture"] = ["perico"]
    profile["aliases"] = {key: phrases for key, phrases in profile["aliases"].items()
                          if not key.startswith("edit_")}
    (tmp_path / "config.json").write_text(json.dumps(profile), encoding="utf-8")
    migrated = config()
    assert migrated["aliases"]["capture"] == ["perico"]
    assert migrated["aliases"]["edit_circle"] == ["editor círculo", "editor circulo"]


def test_localized_config_roundtrip_preserves_custom_phrases(tmp_path, monkeypatch, profile):
    monkeypatch.setattr("testtrace.storage.user_dir", lambda: tmp_path)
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
    monkeypatch.setattr("testtrace.storage.user_dir", lambda: tmp_path)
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
    assert "<title>Caso &lt;prueba&gt; — TestTrace</title>" in html
    assert "data:image/png;base64," in html
    assert 'id="viewer"' in html and "ArrowRight" in html
    assert "Caso &lt;prueba&gt;" in html
    assert "Captura &amp; evidencia" in html


def test_english_reports_translate_labels_and_preserve_user_text(tmp_path, profile, monkeypatch):
    from docx import Document

    monkeypatch.setattr("testtrace.reports.config", lambda: {"language": "en"})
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
    monkeypatch.setattr("testtrace.reports.config", lambda: {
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
    monkeypatch.setattr("testtrace.reports.config", lambda: {"report_footer_image": str(logo)})
    store = Store(tmp_path / "state")
    store.start("document", "Guía", profile)
    folder, session = store.finish("No aplica")
    with pytest.raises(ValueError, match="PNG"):
        export(folder, session, "all")
    assert not list(folder.glob("*.docx"))


def test_compare_captures_highlights_exact_changes_without_modifying_originals(tmp_path):
    from testtrace.image_comparison import compare_images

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
    from testtrace.image_comparison import compare_images

    first, second = tmp_path / "first.png", tmp_path / "second.png"
    Image.new("RGB", (4, 3)).save(first)
    Image.new("RGB", (5, 3)).save(second)
    with pytest.raises(ValueError, match="mismas dimensiones"):
        compare_images(first, second)


@pytest.mark.parametrize("tool", ["circle", "rectangle", "arrow", "text", "blur"])
def test_image_editor_does_not_change_original(tool):
    from testtrace.image_editor import apply_edit

    original = Image.new("RGB", (100, 100), "white")
    original.putpixel((50, 50), (0, 0, 0))
    changed = apply_edit(original, tool, (20, 20), (80, 80), "Nota")
    assert original.getpixel((20, 20)) == (255, 255, 255)
    assert changed.tobytes() != original.tobytes()


def test_image_editor_crop_and_horizontal_arrow():
    from testtrace.image_editor import apply_edit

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
    import testtrace.storage as storage
    import testtrace.windows_capture as windows_capture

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


def test_voice_editor_selects_tool_and_dictates_text(tmp_path, monkeypatch):
    import tkinter as tk
    from testtrace.image_editor import ImageEditor

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    saved = []
    try:
        editor = ImageEditor(root, Image.new("RGB", (100, 100), "white"), True, saved.append, lambda: None)
        editor.handle_voice("edit_rectangle", "editor rectángulo")
        assert editor.tool.get() == "rectangle"
        editor.handle_voice("edit_text", "editor texto")
        editor.pending_text = (10, 10)
        editor.handle_voice(None, "Texto dictado")
        assert editor.image.tobytes() != Image.new("RGB", (100, 100), "white").tobytes()
        assert editor.history
        editor.handle_voice("edit_save", "guardar edición")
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
    monkeypatch.setattr("testtrace.storage.user_dir", lambda: tmp_path / "state")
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
    from testtrace.cli import main
    import testtrace.storage as storage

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


def test_standalone_capture_panel_uses_configured_folder(tmp_path, monkeypatch):
    import tkinter as tk
    from tkinter import ttk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("testtrace.storage.user_dir", lambda: tmp_path / "state")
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
        preview = next(w for w in content.winfo_children() if isinstance(w, ttk.Label))
        assert preview.cget("image")
    finally:
        root.destroy()


def test_capture_confirmation_is_visual_and_requests_audio(tmp_path, monkeypatch):
    import tkinter as tk

    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Interfaz gráfica no disponible: {exc}")
    root.withdraw()
    monkeypatch.setattr("testtrace.storage.user_dir", lambda: tmp_path / "state")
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

    monkeypatch.setattr("testtrace.gui.subprocess.Popen", speak)
    try:
        app = App(root)
        app._capture_saved()
        root.update()
        assert app.capture_notice.winfo_exists()
        assert "Captura guardada" in app.capture_notice.winfo_children()[0].cget("text")
        assert "Captura guardada" in calls[0][-1]
        app._dismiss_capture_notice()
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
    monkeypatch.setattr("testtrace.storage.user_dir", lambda: tmp_path)
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    try:
        App(root)
        root.update_idletasks()
        next(widget for widget in descendants(root)
             if isinstance(widget, ttk.Button) and "Editar comandos de voz" in widget.cget("text")).invoke()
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
    monkeypatch.setattr("testtrace.storage.user_dir", lambda: tmp_path)
    monkeypatch.setattr(App, "toggle_voice", lambda self: None)
    monkeypatch.setattr("testtrace.gui.messagebox.showinfo", lambda *args, **kwargs: None)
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


def test_gui_passes_selected_language_to_voice(monkeypatch, profile):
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
        voice = None
        root = None
        mic_status = Variable()

    profile["language"] = "en"
    monkeypatch.setattr("testtrace.gui.config", lambda: profile)
    monkeypatch.setattr("testtrace.gui.Voice", FakeVoice)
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
        pending_capture = Variable()
        mic_status = Variable()
        start_dialog = None
        pending_description_close = None

    monkeypatch.setattr("testtrace.gui.config", lambda: profile)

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
        pending_capture = Variable()
        mic_status = Variable()
        start_dialog = None
        pending_description_close = None
        capture_audio_count = 1
        capture_audio_until = 0

    monkeypatch.setattr("testtrace.gui.config", lambda: profile)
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
        def __init__(self):
            self.mic_status = Variable()
            self.start_dialog = Dialog()
            self.start_type = Variable("case")
            self.start_name = Variable()
            self.pending_capture = None
            self.saved = False

        def _save_start_dialog(self):
            self.saved = True

    monkeypatch.setattr("testtrace.gui.config", lambda: profile)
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
        def __init__(self):
            self.mic_status = Variable()
            self.start_dialog = None
            self.pending_capture = None
            self.started = False

        def safe(self, callback):
            callback()

        def start(self):
            self.started = True

    monkeypatch.setattr("testtrace.gui.config", lambda: profile)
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
        start_dialog = None

        def __init__(self):
            self.mic_status = Variable()
            self.pending_capture = Variable("nota dictada")
            self.pending_voice_action = None
            self.closed_with = None

        def close_description(self, save):
            self.closed_with = save
            self.pending_capture = None

    monkeypatch.setattr("testtrace.gui.config", lambda: profile)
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
    examples = Path(__file__).resolve().parent.parent / "examples" / "TestTrace-reports"
    with ZipFile(examples / f"{name}.docx") as document:
        xml = "".join(document.read(path).decode("utf-8") for path in document.namelist()
                      if path.startswith("word/") and path.endswith(".xml"))
        assert "Renovacion" in xml
        assert "TestTrace" in xml
        assert "by JEB" in xml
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
    monkeypatch.setattr("testtrace.reports.config", lambda: {"report_theme": "dark"})
    store = Store(tmp_path / "state")
    store.start("case", "Caso oscuro", profile)
    store.capture("Evidencia", grabber=image)
    folder, session = store.finish("Pasado")
    html = export(folder, session, "html")[0].read_text(encoding="utf-8")
    assert 'data-theme="dark"' in html and 'id="theme"' in html and "@@" not in html
