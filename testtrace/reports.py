"""Exportación independiente de Word a partir del manifiesto."""
import base64
import mimetypes
import re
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
from reportlab.platypus import Image as PDFImage, KeepTogether, Paragraph, SimpleDocTemplate, Spacer

from .html_viewer import HTML_TEMPLATE
from .storage import config, safe_filename

DEFAULT_HEADER = "TestTrace | {title} | {name}"
DEFAULT_FOOTER = "by JEB | {project}"


def render_text(template: str, session: dict, title: str) -> str:
    """Sustituye los tokens permitidos sin fallar con llaves desconocidas."""
    profile = session.get("profile", {})
    values = {
        "title": title, "name": session["name"],
        "project": profile.get("project", ""), "system": profile.get("system", ""),
        "environment": profile.get("environment", ""), "build": profile.get("build", ""),
        "executor": profile.get("executor", ""), "date": str(session["started_at"])[:10],
        "result": session.get("result") or "Pendiente",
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
    titles = {"case": "Caso de prueba", "defect": "Defecto", "document": "Documento"}
    if session["type"] not in titles:
        raise ValueError(f"Tipo de documento no válido: {session['type']}")
    title = titles[session["type"]]
    settings = config()
    header_text = render_text(settings.get("report_header", DEFAULT_HEADER) if header is None else header,
                              session, title)
    footer_text = render_text(settings.get("report_footer", DEFAULT_FOOTER) if footer is None else footer,
                              session, title)
    fields = [("Nombre", session["name"])]
    if session["type"] != "document":
        fields.extend([("Proyecto", session["profile"].get("project", "")),
                       ("Sistema", session["profile"].get("system", "")),
                       ("Ambiente", session["profile"].get("environment", "")),
                       ("Build", session["profile"].get("build", "")),
                       ("Ejecutor", session["profile"].get("executor", "")),
                       ("Resultado o estado", session.get("result") or "Pendiente")])
    fields.extend([("Inicio", session["started_at"]), ("Fin", session.get("finished_at") or "Pendiente")])
    if session.get("origin"):
        fields.extend([("Resultado esperado", session.get("expected")),
                       ("Resultado real", session.get("actual")),
                       ("Severidad", session.get("severity")), ("Prioridad", session.get("priority"))])
    if format_ in ("docx", "both", "all"):
        doc = Document()
        section = doc.sections[0]
        section.header.paragraphs[0].text = header_text
        footer_paragraph = section.footer.paragraphs[0]
        footer_paragraph.text = f"{footer_text} | Página "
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
        for key, value in fields:
            cells = table.add_row().cells
            cells[0].text, cells[1].text = key, str(value or "Pendiente")
        doc.add_heading("Evidencias", level=1)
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
        for key, value in fields:
            body.append(Paragraph(f"<b>{escape(key)}:</b> {escape(str(value or 'Pendiente'))}", styles["Normal"]))
        body.extend([Spacer(1, 8 * mm), Paragraph("Evidencias", styles["Heading1"])])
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
            canvas.drawString(20 * mm, 12 * mm, footer_text)
            canvas.drawRightString(A4[0] - 20 * mm, 12 * mm, str(document.page))

        SimpleDocTemplate(str(path), pagesize=A4).build(body, onFirstPage=footer, onLaterPages=footer)
        result.append(path)
    if format_ in ("html", "all"):
        figures = []
        for index, capture in enumerate(session["captures"], 1):
            image_path = folder / capture["file"]
            mime_type = mimetypes.guess_type(image_path.name)[0] or "application/octet-stream"
            encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
            description = capture["description"].strip()
            caption = html_escape(f"{index}. {capture['time']}" + (f" — {description}" if description else ""))
            marker = ' <span class="tag">Hallazgo</span>' if capture.get("finding") else ""
            note = f'<br>{html_escape(description)}' if description else ""
            figures.append(
                f'<figure data-index="{index - 1}" tabindex="0" role="button" aria-label="Ampliar captura {index}">'
                f'<img src="data:{mime_type};base64,{encoded}" alt="{caption}">'
                f'<figcaption><b>{index}.</b> {html_escape(capture["time"])}{marker}'
                f'{note}</figcaption></figure>'
            )
        metadata = "".join(
            f"<tr><th>{html_escape(str(key))}</th><td>{html_escape(str(value or 'Pendiente'))}</td></tr>"
            for key, value in fields
        )
        theme = settings.get("report_theme", "auto")
        if theme not in ("auto", "light", "dark"):
            theme = "auto"
        replacements = {
            "@@TITLE@@": html_escape(title), "@@NAME@@": html_escape(session["name"]),
            "@@HEADER@@": html_escape(header_text), "@@FOOTER@@": html_escape(footer_text),
            "@@RESULT@@": html_escape(str(session.get("result") or "Pendiente")),
            "@@RESULT_CHIP@@": (
                f'<span>Resultado: {html_escape(str(session.get("result") or "Pendiente"))}</span>'
                if session["type"] != "document" else ""
            ),
            "@@THEME@@": theme,
            "@@COUNT@@": str(len(figures)), "@@METADATA@@": metadata,
            "@@FIGURES@@": "".join(figures) or "<p>No hay capturas en esta ejecución.</p>",
        }
        html = HTML_TEMPLATE
        for token, value in replacements.items():
            html = html.replace(token, value)
        path = folder / f"{filename}.html"
        path.write_text(html, encoding="utf-8")
        result.append(path)
    return result
