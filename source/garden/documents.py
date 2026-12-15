from __future__ import annotations

import io
import os
from html import escape


def value(record, key):
    try:
        return record[key]
    except (TypeError, KeyError, IndexError):
        return getattr(record, key)


def image_fit(path: str, max_width: float, max_height: float) -> tuple[float, float]:
    from PIL import Image

    with Image.open(path) as image:
        width, height = image.size
    scale = min(max_width / width, max_height / height, 1.0)
    return width * scale, height * scale


def create_docx(edition, items, profile: dict, language: str) -> io.BytesIO:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt, RGBColor

    labels = {
        "en": {"heading": "INDEX SEMINUM", "copy": "We are pleased to present our Index Seminum {year}.", "ask": "To ask seeds or send seed lists:", "deadline": "Please return your order before {deadline} {year}.", "desiderata": "DESIDERATA", "maximum": "Maximum 10 samples please. Please return order by {deadline} {year}.", "address": "YOUR ADDRESS:"},
        "cs": {"heading": "INDEX SEMINUM", "copy": "Představujeme nabídku semen Index Seminum {year}.", "ask": "Objednávky semen a seznamy zasílejte na:", "deadline": "Objednávku zašlete do {deadline} {year}.", "desiderata": "DESIDERATA – POŽADOVANÁ SEMENA", "maximum": "Maximálně 10 vzorků. Objednávku zašlete do {deadline} {year}.", "address": "VAŠE ADRESA:"},
    }[language]
    year = value(edition, "year")
    deadline = profile.get("return_deadline", "31 May")
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.72)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.82)
    section.right_margin = Inches(0.82)
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(38, 47, 42)
    normal.paragraph_format.space_after = Pt(4)
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = header.add_run(f"{profile.get('garden_title', 'Botanic Garden')}   |   INDEX SEMINUM {year}")
    run.font.name = "Arial"
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(218, 111, 36)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_run = footer.add_run(profile.get("garden_name", "Botanic Garden"))
    footer_run.font.size = Pt(8)
    footer_run.font.color.rgb = RGBColor(110, 120, 114)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(36)
    p.paragraph_format.space_after = Pt(18)
    title = p.add_run(f"{labels['heading']} {year}")
    title.bold = True
    title.font.name = "Arial"
    title.font.size = Pt(30)
    title.font.color.rgb = RGBColor(224, 119, 43)

    image_path = profile.get("_title_image_path")
    if image_path:
        width, height = image_fit(image_path, 4.8, 2.0)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(14)
        p.add_run().add_picture(image_path, width=Inches(width), height=Inches(height))

    for line, size in (
        (profile.get("garden_name", ""), 15),
        (profile.get("faculty", ""), 13),
        (profile.get("garden_title", "Botanic Garden"), 15),
        (profile.get("postal_address", ""), 11),
        (profile.get("phone", ""), 10),
        (profile.get("contact_email", ""), 10),
    ):
        if line:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(1)
            r = p.add_run(line)
            r.font.size = Pt(size)
            if line in {profile.get("garden_name"), profile.get("garden_title")}:
                r.bold = True
    for value_name in ("dean", "director", "curators", "index_coordinator"):
        content = profile.get(value_name)
        if content:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(8)
            p.add_run(content)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(16)
    p.add_run(labels["copy"].format(year=year))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.add_run(labels["ask"])
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(profile.get("index_email", ""))
    r.bold = True
    r.font.color.rgb = RGBColor(218, 111, 36)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    p.add_run(labels["deadline"].format(deadline=deadline, year=year))

    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"INDEX SEMINUM {year}")
    r.bold = True
    r.font.size = Pt(16)
    r.font.color.rgb = RGBColor(218, 111, 36)
    current_family = None
    for number, item in enumerate(items, 1):
        family = value(item, "family")
        if family != current_family:
            current_family = family
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(9)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(family)
            r.bold = True
            r.italic = True
            r.font.size = Pt(12)
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.18)
        p.paragraph_format.first_line_indent = Inches(-0.18)
        p.paragraph_format.space_after = Pt(1)
        p.add_run(f"{number}.  ")
        r = p.add_run(value(item, "scientific_name"))
        r.italic = True
        code = value(item, "ipen")
        if code:
            ipen_run = p.add_run(f"   [{code}]")
            ipen_run.font.size = Pt(8)
            ipen_run.font.color.rgb = RGBColor(105, 115, 110)

    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(20)
    r = p.add_run(f"{labels['desiderata']} {year}")
    r.bold = True
    r.font.size = Pt(19)
    r.font.color.rgb = RGBColor(218, 111, 36)
    for line in (profile.get("garden_name", ""), profile.get("faculty", ""), profile.get("garden_title", "Botanic Garden"), profile.get("postal_address", ""), f"e-mail: {profile.get('index_email', '')}"):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(1)
        r = p.add_run(line)
        r.bold = True
        r.font.size = Pt(11)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    p.add_run(labels["maximum"].format(deadline=deadline, year=year)).bold = True
    table = doc.add_table(rows=1, cols=10)
    table.autofit = True
    for cell in table.rows[0].cells:
        cell.text = "\n\n"
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(25)
    p.add_run(labels["address"]).bold = True
    stream = io.BytesIO()
    doc.save(stream)
    stream.seek(0)
    return stream


def create_pdf(edition, items, profile: dict, language: str) -> io.BytesIO:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Image as PdfImage
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    font_path = next((p for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ) if os.path.exists(p)), None)
    bold_path = next((p for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
    ) if os.path.exists(p)), None)
    if font_path and "GardenSans" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("GardenSans", font_path))
    if bold_path and "GardenSans-Bold" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("GardenSans-Bold", bold_path))
    font = "GardenSans" if font_path else "Helvetica"
    bold = "GardenSans-Bold" if bold_path else "Helvetica-Bold"
    if font_path:
        pdfmetrics.registerFontFamily("GardenSans", normal="GardenSans", bold=bold, italic="GardenSans", boldItalic=bold)
    labels = {
        "en": {"copy": "We are pleased to present our Index Seminum {year}.", "ask": "To ask seeds or send seed lists:", "deadline": "Please return your order before {deadline} {year}.", "desiderata": "DESIDERATA", "maximum": "Maximum 10 samples please. Please return order by {deadline} {year}.", "address": "YOUR ADDRESS:"},
        "cs": {"copy": "Představujeme nabídku semen Index Seminum {year}.", "ask": "Objednávky semen a seznamy zasílejte na:", "deadline": "Objednávku zašlete do {deadline} {year}.", "desiderata": "DESIDERATA – POŽADOVANÁ SEMENA", "maximum": "Maximálně 10 vzorků. Objednávku zašlete do {deadline} {year}.", "address": "VAŠE ADRESA:"},
    }[language]
    year = value(edition, "year")
    deadline = escape(profile.get("return_deadline", "31 May"))
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="GardenTitle", parent=styles["Title"], fontName=bold, fontSize=25, leading=31, textColor=colors.HexColor("#df762b"), alignment=TA_CENTER, spaceAfter=22))
    styles.add(ParagraphStyle(name="GardenCenter", parent=styles["Normal"], fontName=font, fontSize=11, leading=16, alignment=TA_CENTER, spaceAfter=3))
    styles.add(ParagraphStyle(name="GardenFamily", parent=styles["Heading3"], fontName=bold, fontSize=12, leading=16, textColor=colors.HexColor("#42614d"), spaceBefore=10, spaceAfter=4, keepWithNext=True))
    styles.add(ParagraphStyle(name="GardenEntry", parent=styles["Normal"], fontName=font, fontSize=10, leading=14, leftIndent=9, firstLineIndent=-9, spaceAfter=2))
    styles.add(ParagraphStyle(name="GardenSmall", parent=styles["Normal"], fontName=font, fontSize=9, leading=12, alignment=TA_CENTER, spaceAfter=2))
    output = io.BytesIO()
    doc = SimpleDocTemplate(output, pagesize=A4, rightMargin=19 * mm, leftMargin=19 * mm, topMargin=17 * mm, bottomMargin=20 * mm, title=f"Index Seminum {year}", author=profile.get("garden_title", "Botanic Garden"))

    def decorate(canvas, document):
        canvas.saveState()
        width, height = A4
        canvas.setFillColor(colors.HexColor("#e47a2c"))
        canvas.rect(0, height - 12 * mm, width, 12 * mm, fill=1, stroke=0)
        canvas.setFont(font, 9)
        canvas.setFillColor(colors.white)
        canvas.drawRightString(width - 18 * mm, height - 8 * mm, f"INDEX SEMINUM {year}")
        canvas.setFillColor(colors.HexColor("#e47a2c"))
        canvas.rect(width - 24 * mm, 7 * mm, 15 * mm, 10 * mm, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont(bold, 9)
        canvas.drawCentredString(width - 16.5 * mm, 10.5 * mm, str(document.page))
        canvas.restoreState()

    story = [Spacer(1, 25 * mm), Paragraph(f"INDEX SEMINUM {year}", styles["GardenTitle"])]
    image_path = profile.get("_title_image_path")
    if image_path:
        image_width, image_height = image_fit(image_path, 150 * mm, 55 * mm)
        story.extend((Spacer(1, 2 * mm), PdfImage(image_path, width=image_width, height=image_height), Spacer(1, 3 * mm)))
    for line, size in (
        (profile.get("garden_name", ""), 15),
        (profile.get("faculty", ""), 13),
        (profile.get("garden_title", "Botanic Garden"), 15),
        (profile.get("postal_address", ""), 11),
        (profile.get("phone", ""), 10),
        (profile.get("contact_email", ""), 10),
    ):
        if line:
            story.append(Paragraph(escape(line), ParagraphStyle(f"cover{len(story)}", parent=styles["GardenCenter"], fontName=bold if size >= 13 else font, fontSize=size, leading=size + 5)))
    for staff in (profile.get("dean"), profile.get("director"), profile.get("curators"), profile.get("index_coordinator")):
        if staff:
            story.extend((Spacer(1, 6 * mm), Paragraph(escape(staff), styles["GardenCenter"])))
    story.extend((Spacer(1, 11 * mm), Paragraph(labels["copy"].format(year=year), styles["GardenCenter"]), Spacer(1, 5 * mm), Paragraph(labels["ask"], styles["GardenCenter"]), Paragraph(f"<b><font color='#df762b'>{escape(profile.get('index_email', ''))}</font></b>", styles["GardenCenter"]), Spacer(1, 4 * mm), Paragraph(labels["deadline"].format(deadline=deadline, year=year), styles["GardenCenter"]), PageBreak(), Paragraph(f"INDEX SEMINUM {year}", styles["Heading2"])))
    current_family = None
    for number, item in enumerate(items, 1):
        family = value(item, "family")
        if family != current_family:
            current_family = family
            story.append(Paragraph(escape(current_family), styles["GardenFamily"]))
        name = escape(value(item, "scientific_name"))
        code_value = value(item, "ipen")
        code = f" <font size='7' color='#758078'>[{escape(code_value)}]</font>" if code_value else ""
        story.append(Paragraph(f"{number}. <i>{name}</i>{code}", styles["GardenEntry"]))
    story.extend((PageBreak(), Spacer(1, 8 * mm), Paragraph(f"{labels['desiderata']} {year}", styles["GardenTitle"])))
    for line in (profile.get("garden_name", ""), profile.get("faculty", ""), profile.get("garden_title", "Botanic Garden"), profile.get("postal_address", ""), f"e-mail: {profile.get('index_email', '')}"):
        story.append(Paragraph(f"<b>{escape(line)}</b>", styles["GardenSmall"]))
    story.extend((Spacer(1, 10 * mm), Paragraph(f"<b>{labels['maximum'].format(deadline=deadline, year=year)}</b>", styles["Normal"])))
    cells = Table([["" for _ in range(10)]], colWidths=[(A4[0] - 38 * mm) / 10] * 10, rowHeights=[15 * mm])
    cells.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#454545"))]))
    story.extend((cells, Spacer(1, 15 * mm), Paragraph(f"<b>{labels['address']}</b>", styles["Normal"])))
    doc.build(story, onFirstPage=decorate, onLaterPages=decorate)
    output.seek(0)
    return output
