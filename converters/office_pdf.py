"""
Word / PowerPoint / Excel <-> PDF conversions.

High-fidelity path: LibreOffice headless (soffice) - preserves layout,
fonts, images, formatting almost exactly like opening "Save As PDF" in
the real app.

Fallback path (used automatically if LibreOffice isn't installed): a
pure-Python reconstruction. It preserves TEXT and basic structure but not
pixel-perfect layout - clearly labelled as "quick" in the GUI.
"""
import os
import shutil
import tempfile

from core.soffice import convert_via_soffice, SofficeNotFound, is_available as soffice_available


# ---------------------------------------------------------------------------
# ANY office format -> PDF (docx, pptx, xlsx all funnel through here)
# ---------------------------------------------------------------------------

def _office_to_pdf_via_soffice(input_path, output_path, progress):
    if progress:
        progress("Converting with LibreOffice...", 0.3)
    with tempfile.TemporaryDirectory(prefix="office2pdf_") as tmp:
        converted = convert_via_soffice(input_path, tmp, "pdf")
        shutil.copyfile(converted, output_path)
    if progress:
        progress("Done", 1.0)
    return output_path


def docx_to_pdf(input_paths, output_path, options=None, progress=None):
    if len(input_paths) != 1:
        raise ValueError("Select exactly one Word document.")
    input_path = input_paths[0]
    try:
        return _office_to_pdf_via_soffice(input_path, output_path, progress)
    except SofficeNotFound:
        return _docx_to_pdf_fallback(input_path, output_path, progress)


def pptx_to_pdf(input_paths, output_path, options=None, progress=None):
    if len(input_paths) != 1:
        raise ValueError("Select exactly one PowerPoint file.")
    input_path = input_paths[0]
    try:
        return _office_to_pdf_via_soffice(input_path, output_path, progress)
    except SofficeNotFound:
        return _pptx_to_pdf_fallback(input_path, output_path, progress)


def xlsx_to_pdf(input_paths, output_path, options=None, progress=None):
    if len(input_paths) != 1:
        raise ValueError("Select exactly one Excel file.")
    input_path = input_paths[0]
    try:
        return _office_to_pdf_via_soffice(input_path, output_path, progress)
    except SofficeNotFound:
        from converters.csv_excel_pdf import excel_to_pdf as _fallback_excel_to_pdf
        return _fallback_excel_to_pdf(input_paths, output_path, options, progress)


# ---------------------------------------------------------------------------
# Fallback: docx -> pdf using python-docx (text) + reportlab (render)
# ---------------------------------------------------------------------------

def _docx_to_pdf_fallback(input_path, output_path, progress):
    from docx import Document
    from reportlab.lib.pagesizes import LETTER
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from xml.sax.saxutils import escape

    if progress:
        progress("LibreOffice not found - using quick text-only fallback...", 0.2)

    doc = Document(input_path)
    styles = getSampleStyleSheet()
    story = []
    total = max(len(doc.paragraphs), 1)
    for i, para in enumerate(doc.paragraphs):
        if progress and i % 5 == 0:
            progress(f"Reading paragraph {i + 1}/{total}", 0.2 + 0.6 * i / total)
        text = escape(para.text)
        if not text.strip():
            story.append(Spacer(1, 10))
            continue
        style_name = "Heading2" if para.style and "Heading" in (para.style.name or "") else "BodyText"
        story.append(Paragraph(text, styles[style_name]))
        story.append(Spacer(1, 6))

    if progress:
        progress("Writing PDF...", 0.9)
    pdf = SimpleDocTemplate(output_path, pagesize=LETTER,
                             leftMargin=1 * inch, rightMargin=1 * inch,
                             topMargin=1 * inch, bottomMargin=1 * inch)
    pdf.build(story or [Paragraph("(empty document)", styles["BodyText"])])
    if progress:
        progress("Done (quick text-only conversion)", 1.0)
    return output_path


# ---------------------------------------------------------------------------
# Fallback: pptx -> pdf - one page per slide, text only
# ---------------------------------------------------------------------------

def _pptx_to_pdf_fallback(input_path, output_path, progress):
    from pptx import Presentation
    from reportlab.lib.pagesizes import landscape, LETTER
    from reportlab.lib.units import inch
    from reportlab.pdfgen import canvas

    if progress:
        progress("LibreOffice not found - using quick text-only fallback...", 0.2)

    prs = Presentation(input_path)
    page_size = landscape(LETTER)
    c = canvas.Canvas(output_path, pagesize=page_size)
    width, height = page_size
    total = max(len(prs.slides), 1)

    for i, slide in enumerate(prs.slides):
        if progress:
            progress(f"Rendering slide {i + 1}/{total}", 0.2 + 0.7 * i / total)
        y = height - 1 * inch
        c.setFont("Helvetica-Bold", 20)
        c.drawString(0.75 * inch, y, f"Slide {i + 1}")
        y -= 0.5 * inch
        c.setFont("Helvetica", 14)
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            for para in shape.text_frame.paragraphs:
                text = "".join(run.text for run in para.runs) or para.text
                if not text.strip():
                    continue
                for line in _wrap_text(text, 90):
                    if y < 0.75 * inch:
                        c.showPage()
                        y = height - 0.75 * inch
                        c.setFont("Helvetica", 14)
                    c.drawString(0.75 * inch, y, line)
                    y -= 0.3 * inch
        c.showPage()
    c.save()
    if progress:
        progress("Done (quick text-only conversion)", 1.0)
    return output_path


def _wrap_text(text, width):
    import textwrap
    return textwrap.wrap(text, width=width) or [""]


# ---------------------------------------------------------------------------
# PDF -> Word (text reconstruction, one paragraph per PDF text block)
# ---------------------------------------------------------------------------

def pdf_to_docx(input_paths, output_path, options=None, progress=None):
    import pymupdf as fitz
    from docx import Document

    if len(input_paths) != 1:
        raise ValueError("Select exactly one PDF.")
    pdf_path = input_paths[0]

    doc = fitz.open(pdf_path)
    out = Document()
    total = len(doc)
    for i, page in enumerate(doc):
        if progress:
            progress(f"Reading page {i + 1}/{total}", i / max(total, 1))
        if i > 0:
            out.add_page_break()
        text = page.get_text("text")
        for line in text.split("\n"):
            out.add_paragraph(line)
    doc.close()

    if progress:
        progress("Writing DOCX...", 0.95)
    out.save(output_path)
    if progress:
        progress("Done (text-only reconstruction - layout/images not preserved)", 1.0)
    return output_path


# ---------------------------------------------------------------------------
# PDF -> PowerPoint (each PDF page becomes one full-slide image - preserves
# exact visual layout, since PDFs don't have "editable text boxes" to map to
# native pptx shapes reliably)
# ---------------------------------------------------------------------------

def pdf_to_pptx(input_paths, output_path, options=None, progress=None):
    import pymupdf as fitz
    from pptx import Presentation
    from pptx.util import Inches

    if len(input_paths) != 1:
        raise ValueError("Select exactly one PDF.")
    pdf_path = input_paths[0]
    dpi = int((options or {}).get("dpi") or 150)

    doc = fitz.open(pdf_path)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    total = len(doc)

    with tempfile.TemporaryDirectory(prefix="pdf2pptx_") as tmp:
        for i, page in enumerate(doc):
            if progress:
                progress(f"Rendering page {i + 1}/{total}", i / max(total, 1))
            pix = page.get_pixmap(matrix=matrix)
            img_path = os.path.join(tmp, f"page_{i}.png")
            pix.save(img_path)

            slide = prs.slides.add_slide(blank_layout)
            slide.shapes.add_picture(img_path, 0, 0,
                                      width=prs.slide_width, height=prs.slide_height)
        if progress:
            progress("Writing PPTX...", 0.95)
        prs.save(output_path)
    doc.close()
    if progress:
        progress("Done (slides are page images - exact layout preserved, text not editable)", 1.0)
    return output_path
