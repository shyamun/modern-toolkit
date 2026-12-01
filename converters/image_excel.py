"""Image -> Excel (OCR table extraction) and Excel -> Image (sheet render)."""
import os
import re
import tempfile
import shutil


def image_to_excel(input_paths, output_path, options=None, progress=None):
    """
    OCR an image of a table and write the detected rows/columns into an
    .xlsx file. Column-splitting is heuristic (runs of 2+ spaces or tabs),
    so results are best on clean, well-aligned table screenshots/scans.
    """
    import pytesseract
    from PIL import Image
    from openpyxl import Workbook

    if len(input_paths) != 1:
        raise ValueError("Select exactly one image.")

    try:
        if progress:
            progress("Running OCR...", 0.2)
        img = Image.open(input_paths[0])
        text = pytesseract.image_to_string(img)
    except Exception as exc:
        raise RuntimeError(
            "OCR failed. Make sure Tesseract OCR is installed on your system "
            "(see requirements.txt for install links).\n"
            f"Underlying error: {exc}"
        ) from exc

    if progress:
        progress("Parsing table structure...", 0.7)
    wb = Workbook()
    ws = wb.active
    any_rows = False
    for line in text.split("\n"):
        if not line.strip():
            continue
        cells = re.split(r"\t+|\s{2,}", line.strip())
        ws.append(cells)
        any_rows = True

    if not any_rows:
        raise ValueError("No text was detected in this image.")

    if progress:
        progress("Writing Excel file...", 0.95)
    wb.save(output_path)
    if progress:
        progress("Done (columns are guessed from spacing - review before use)", 1.0)
    return output_path


def excel_to_image(input_paths, output_path, options=None, progress=None):
    """
    Render an Excel sheet as an image. Prefers LibreOffice (xlsx -> pdf ->
    image) for accurate cell formatting; falls back to a simple grid drawn
    with Pillow if LibreOffice isn't installed.
    """
    from core.soffice import is_available as soffice_available

    if len(input_paths) != 1:
        raise ValueError("Select exactly one Excel file.")
    input_path = input_paths[0]

    if soffice_available():
        return _excel_to_image_via_soffice(input_path, output_path, progress)
    return _excel_to_image_fallback(input_path, output_path, options, progress)


def _excel_to_image_via_soffice(input_path, output_path, progress):
    from converters.office_pdf import _office_to_pdf_via_soffice
    import pymupdf as fitz

    with tempfile.TemporaryDirectory(prefix="xlsx2img_") as tmp:
        pdf_path = os.path.join(tmp, "sheet.pdf")
        if progress:
            progress("Converting sheet to PDF...", 0.3)
        _office_to_pdf_via_soffice(input_path, pdf_path, None)

        if progress:
            progress("Rendering image...", 0.7)
        doc = fitz.open(pdf_path)
        page = doc[0]
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
        pix.save(output_path)
        doc.close()

    if progress:
        progress("Done", 1.0)
    return output_path


def _excel_to_image_fallback(input_path, output_path, options, progress):
    from openpyxl import load_workbook
    from PIL import Image, ImageDraw, ImageFont

    if progress:
        progress("LibreOffice not found - drawing a basic grid...", 0.2)
    wb = load_workbook(input_path, data_only=True)
    ws = wb[(options or {}).get("sheet")] if options and options.get("sheet") else wb.active

    rows = [[("" if c.value is None else str(c.value)) for c in row] for row in ws.iter_rows()]
    if not rows:
        rows = [["(empty sheet)"]]

    col_count = max(len(r) for r in rows)
    col_widths = [max(len(r[c]) if c < len(r) else 0 for r in rows) for c in range(col_count)]
    col_widths = [max(6, min(w, 30)) for w in col_widths]

    char_w, row_h, pad = 8, 22, 10
    img_w = sum(w * char_w + pad * 2 for w in col_widths) + 2
    img_h = row_h * len(rows) + 2

    img = Image.new("RGB", (img_w, img_h), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 13)
    except Exception:
        font = ImageFont.load_default()

    y = 0
    for r, row in enumerate(rows):
        if progress and r % 20 == 0:
            progress(f"Drawing row {r + 1}/{len(rows)}", 0.2 + 0.7 * r / max(len(rows), 1))
        x = 0
        for c in range(col_count):
            w = col_widths[c] * char_w + pad * 2
            fill = "#2b2d42" if r == 0 else ("#f2f2f7" if r % 2 else "white")
            draw.rectangle([x, y, x + w, y + row_h], outline="#cccccc", fill=fill)
            text = row[c] if c < len(row) else ""
            text_color = "white" if r == 0 else "black"
            draw.text((x + pad, y + 4), text[:60], fill=text_color, font=font)
            x += w
        y += row_h

    if progress:
        progress("Saving image...", 0.95)
    img.save(output_path)
    if progress:
        progress("Done (basic grid render - install LibreOffice for exact formatting)", 1.0)
    return output_path
