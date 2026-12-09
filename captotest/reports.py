"""Exportación independiente de Word a partir del manifiesto."""
import base64
import json
import mimetypes
import re
from io import BytesIO
from pathlib import Path
from html import escape as html_escape
from xml.sax.saxutils import escape

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Image as PDFImage, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .html_viewer import HTML_TEMPLATE
from .config_translation import DEFAULT_FOOTER
from .i18n import LocalizedValueError
from .storage import config, safe_filename

DEFAULT_HEADER = "CaptoTest | {title} | {name}"
REPORT_TEXT = {
    "es": {
        "case": "Caso de prueba", "defect": "Defecto", "document": "Documento",
        "name": "Nombre", "project": "Proyecto", "system": "Sistema", "environment": "Ambiente",
        "build": "Build", "executor": "Ejecutor", "result": "Resultado o estado",
        "start": "Inicio", "end": "Fin", "expected": "Resultado esperado", "actual": "Resultado real",
        "severity": "Severidad", "priority": "Prioridad", "criticality": "Criticidad", "pending": "Pendiente",
        "evidence": "Evidencias", "page": "Página", "finding": "Hallazgo", "capture": "Captura",
        "captures": "capturas", "enlarge": "Ampliar captura", "data": "Datos de la ejecución",
        "empty": "No hay capturas en esta ejecución.", "result_label": "Resultado",
        "dark": "Modo oscuro", "light": "Modo claro", "previous": "Anterior", "next": "Siguiente",
        "previous_capture": "Captura anterior",
        "zoom": "Acercar / ajustar", "close": "Cerrar", "of": "de",
        "horizontal": "Horizontal", "vertical": "Vertical",
        "instructions": "Haz clic en una captura para verla ampliada. Usa las flechas para navegar, + para acercar y Esc para cerrar.",
    },
    "en": {
        "case": "Test case", "defect": "Defect", "document": "Document",
        "name": "Name", "project": "Project", "system": "System", "environment": "Environment",
        "build": "Build", "executor": "Tester", "result": "Result or status",
        "start": "Start", "end": "End", "expected": "Expected result", "actual": "Actual result",
        "severity": "Severity", "priority": "Priority", "criticality": "Criticality", "pending": "Pending",
        "evidence": "Evidence", "page": "Page", "finding": "Finding", "capture": "Capture",
        "captures": "captures", "enlarge": "Enlarge capture", "data": "Run details",
        "empty": "There are no captures in this run.", "result_label": "Result",
        "dark": "Dark mode", "light": "Light mode", "previous": "Previous", "next": "Next",
        "previous_capture": "Previous capture",
        "zoom": "Zoom / fit", "close": "Close", "of": "of",
        "horizontal": "Horizontal", "vertical": "Vertical",
        "instructions": "Click a capture to enlarge it. Use the arrow keys to navigate, + to zoom and Esc to close.",
    },
}
RESULT_LABELS = {
    "en": {"Pasado": "Passed", "Fallado": "Failed", "Bloqueado": "Blocked",
           "No ejecutado": "Not run", "Abierto": "Open", "No aplica": "Not applicable"},
    "es": {"Passed": "Pasado", "Failed": "Fallado", "Blocked": "Bloqueado",
           "Not run": "No ejecutado", "Open": "Abierto", "Not applicable": "No aplica"},
}


def render_text(template: str, session: dict, title: str, language: str = "es") -> str:
    """Sustituye los tokens permitidos sin fallar con llaves desconocidas."""
    profile = session.get("profile", {})
    values = {
        "title": title, "name": session["name"],
        "project": profile.get("project", ""), "system": profile.get("system", ""),
        "environment": profile.get("environment", ""), "build": profile.get("build", ""),
        "executor": profile.get("executor", ""), "date": str(session["started_at"])[:10],
        "result": RESULT_LABELS[language].get(session.get("result"), session.get("result"))
                  or REPORT_TEXT[language]["pending"],
    }
    template = re.sub(r"\s*\|\s*\{id\}", "", template)
    template = re.sub(r"\{id\}\s*\|\s*", "", template)
    template = template.replace("{id}", "")
    for key, value in values.items():
        template = template.replace("{" + key + "}", str(value or ""))
    return template


def export(folder: Path, session: dict, format_: str, header: str | None = None,
           footer: str | None = None) -> list[Path]:
    if format_ not in ("docx", "pdf", "html", "both", "all"):
        raise ValueError("El formato debe ser docx, pdf, html, both o all.")
    folder = Path(folder)
    result = []
    filename = safe_filename(session["name"])
    if session["type"] not in ("case", "defect", "document"):
        raise ValueError(f"Tipo de documento no válido: {session['type']}")
    settings = config()
    language = settings.get("language", "es")
    labels = REPORT_TEXT[language]
    title = labels[session["type"]]
    result_text = RESULT_LABELS[language].get(session.get("result"), session.get("result")) or labels["pending"]
    header_text = render_text(settings.get("report_header", DEFAULT_HEADER) if header is None else header,
                              session, title, language)
    footer_text = render_text(settings.get("report_footer", DEFAULT_FOOTER) if footer is None else footer,
                              session, title, language)
    footer_image = None
    footer_image_size = None
    image_path = settings.get("report_footer_image", "").strip()
    if image_path:
        image_bytes = Path(image_path).expanduser().read_bytes()
        with Image.open(BytesIO(image_bytes)) as logo:
            if logo.format != "PNG":
                raise LocalizedValueError("La imagen del pie de página debe ser PNG.",
                                          "The footer image must be PNG.")
            footer_image_size = logo.size
            logo.verify()
        footer_image = image_bytes
    fields = [(labels["name"], session["name"])]
    if session["type"] != "document":
        fields.extend([(labels["project"], session["profile"].get("project", "")),
                       (labels["system"], session["profile"].get("system", "")),
                       (labels["environment"], session["profile"].get("environment", "")),
                       (labels["build"], session["profile"].get("build", "")),
                       (labels["executor"], session["profile"].get("executor", "")),
                       (labels["result"], result_text)])
    fields.extend([(labels["start"], session["started_at"]), (labels["end"], session.get("finished_at"))])
    if session.get("origin"):
        fields.extend([(labels["expected"], session.get("expected")),
                       (labels["actual"], session.get("actual")),
                       (labels["severity"], session.get("severity")), (labels["priority"], session.get("priority"))])
        if session.get("criticality"):
            fields.append((labels["criticality"], session["criticality"]))
    if format_ in ("docx", "both", "all"):
        doc = Document()
        section = doc.sections[0]
        section.header.paragraphs[0].text = header_text
        footer_paragraph = section.footer.paragraphs[0]
        if footer_image and footer_image_size:
            width, height = footer_image_size
            scale = min(25 * mm / width, 8 * mm / height)
            footer_paragraph.add_run().add_picture(BytesIO(footer_image), width=int(width * scale * 12700))
            footer_paragraph.add_run("  ")
        footer_paragraph.add_run(f"{footer_text} | {labels['page']} ")
        page_field = footer_paragraph.add_run()._r
        for kind, text in (("begin", None), (None, " PAGE "), ("end", None)):
            if kind:
                element = OxmlElement("w:fldChar")
                element.set(qn("w:fldCharType"), kind)
            else:
                element = OxmlElement("w:instrText")
                element.set(qn("xml:space"), "preserve")
                element.text = text
            page_field.append(element)
        doc.add_heading(title, 0)
        table = doc.add_table(rows=0, cols=2)
        table.style = "Table Grid"
        for index, (key, value) in enumerate(fields):
            cells = table.add_row().cells
            cells[0].text, cells[1].text = key, str(value or labels["pending"])
            for cell, fill in zip(cells, ("D6E8FA", "F2F7FC" if index % 2 == 0 else "FFFFFF")):
                shading = OxmlElement("w:shd")
                shading.set(qn("w:fill"), fill)
                cell._tc.get_or_add_tcPr().append(shading)
        doc.add_heading(labels["evidence"], level=1)
        for index, capture in enumerate(session["captures"], 1):
            doc.add_picture(str(folder / capture["file"]), width=Inches(6))
            caption = f"{index}. {capture['time']}"
            if capture["description"].strip():
                caption += f" — {capture['description']}"
            doc.add_paragraph(caption)
        path = folder / f"{filename}.docx"
        doc.save(str(path))
        result.append(path)
    if format_ in ("pdf", "both", "all"):
        path = folder / f"{filename}.pdf"
        styles = getSampleStyleSheet()
        body = [Paragraph(escape(title), styles["Title"])]
        rows = [[Paragraph(f"<b>{escape(key)}</b>", styles["Normal"]),
                 Paragraph(escape(str(value or labels["pending"])).replace("\n", "<br/>"), styles["Normal"])]
                for key, value in fields]
        table = Table(rows, colWidths=[45 * mm, 110 * mm], hAlign="LEFT", splitByRow=1, splitInRow=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#d6e8fa")),
            ("ROWBACKGROUNDS", (1, 0), (1, -1), [colors.HexColor("#f2f7fc"), colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b7cde2")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        body.append(table)
        body.extend([Spacer(1, 8 * mm), Paragraph(labels["evidence"], styles["Heading1"])])
        for index, capture in enumerate(session["captures"], 1):
            image_path = folder / capture["file"]
            with Image.open(image_path) as image:
                w, h = image.size
            scale = min(170 * mm / w, 185 * mm / h)
            image = PDFImage(str(image_path), width=w * scale, height=h * scale)
            caption_text = f"{index}. {capture['time']}"
            if capture["description"].strip():
                caption_text += f" — {capture['description']}"
            caption = Paragraph(escape(caption_text), styles["Normal"])
            body.append(KeepTogether([image, caption, Spacer(1, 5 * mm)]))

        def footer(canvas, document):
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(colors.black)
            canvas.drawString(20 * mm, A4[1] - 12 * mm, header_text)
            text_x = 20 * mm
            if footer_image and footer_image_size:
                width, height = footer_image_size
                scale = min(25 * mm / width, 8 * mm / height)
                canvas.drawImage(ImageReader(BytesIO(footer_image)), text_x, 10 * mm,
                                 width=width * scale, height=height * scale, mask="auto")
                text_x += width * scale + 3 * mm
            canvas.drawString(text_x, 12 * mm, footer_text)
            canvas.drawRightString(A4[0] - 20 * mm, 12 * mm, str(document.page))

        SimpleDocTemplate(str(path), pagesize=A4).build(body, onFirstPage=footer, onLaterPages=footer)
        result.append(path)
    if format_ in ("html", "all"):
        figures = []
        capture_numbers = {capture["id"]: index for index, capture in enumerate(session["captures"], 1)}
        findings = {finding["capture_id"]: finding for finding in session.get("findings", [])}
        for index, capture in enumerate(session["captures"], 1):
            image_path = folder / capture["file"]
            mime_type = mimetypes.guess_type(image_path.name)[0] or "application/octet-stream"
            encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
            description = capture["description"].strip()
            caption = html_escape(f"{index}. {capture['time']}" + (f" — {description}" if description else ""))
            finding = findings.get(capture["id"])
            marker = f' <span class="tag">{html_escape(labels["finding"])}</span>' if finding else ""
            previous = capture_numbers.get(finding.get("previous_capture_id")) if finding else None
            previous_link = (f'<br><a href="#capture-{previous}">'
                             f'{html_escape(labels["previous_capture"])}: {previous}</a>' if previous else "")
            note = f'<br>{html_escape(description)}' if description else ""
            figures.append(
                f'<figure id="capture-{index}" data-index="{index - 1}">'
                f'<button type="button" class="capture-button" aria-label="{html_escape(labels["enlarge"])} {index}">'
                f'<img src="data:{mime_type};base64,{encoded}" alt="{caption}"></button>'
                f'<figcaption><b>{index}.</b> {html_escape(capture["time"])}{marker}'
                f'{note}{previous_link}</figcaption></figure>'
            )
        metadata = "".join(
            f"<tr><th>{html_escape(str(key))}</th><td>{html_escape(str(value or labels['pending']))}</td></tr>"
            for key, value in fields
        )
        theme = settings.get("report_theme", "auto")
        if theme not in ("auto", "light", "dark"):
            theme = "auto"
        replacements = {
            "@@TITLE@@": html_escape(title), "@@NAME@@": html_escape(session["name"]),
            "@@LANG@@": language,
            "@@HEADER@@": html_escape(header_text), "@@FOOTER@@": html_escape(footer_text),
            "@@FOOTER_IMAGE@@": (
                f'<img class="footer-image" alt="Logo" src="data:image/png;base64,'
                f'{base64.b64encode(footer_image).decode("ascii")}">'
                if footer_image else ""
            ),
            "@@RESULT_CHIP@@": (
                f'<span>{html_escape(labels["result_label"])}: {html_escape(str(result_text))}</span>'
                if session["type"] != "document" else ""
            ),
            "@@DARK_LABEL@@": html_escape(labels["dark"]),
            "@@DARK_JSON@@": json.dumps(labels["dark"], ensure_ascii=True),
            "@@LIGHT_JSON@@": json.dumps(labels["light"], ensure_ascii=True),
            "@@CAPTURES_LABEL@@": html_escape(labels["capture"].lower() if len(figures) == 1
                                              else labels["captures"]),
            "@@DATA_LABEL@@": html_escape(labels["data"]),
            "@@EVIDENCE_LABEL@@": html_escape(labels["evidence"]),
            "@@VIEWER_INSTRUCTIONS@@": html_escape(labels["instructions"]),
            "@@PREVIOUS@@": html_escape(labels["previous"]),
            "@@NEXT@@": html_escape(labels["next"]),
            "@@ZOOM@@": html_escape(labels["zoom"]),
            "@@HORIZONTAL@@": html_escape(labels["horizontal"]),
            "@@VERTICAL@@": html_escape(labels["vertical"]),
            "@@CLOSE@@": html_escape(labels["close"]),
            "@@CAPTURE_JSON@@": json.dumps(labels["capture"], ensure_ascii=True),
            "@@OF_JSON@@": json.dumps(labels["of"], ensure_ascii=True),
            "@@THEME@@": theme,
            "@@COUNT@@": str(len(figures)), "@@METADATA@@": metadata,
            "@@FIGURES@@": "".join(figures) or f"<p>{html_escape(labels['empty'])}</p>",
        }
        html = re.sub(r"@@[A-Z_]+@@", lambda match: replacements[match.group()], HTML_TEMPLATE)
        path = folder / f"{filename}.html"
        path.write_text(html, encoding="utf-8")
        result.append(path)
    return result
