"""CSV <-> PDF, Excel <-> PDF, and PDF table extraction -> CSV/Excel."""
import csv
import os


def _read_csv_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.reader(f))


def csv_to_pdf(input_paths, output_path, options=None, progress=None):
    from reportlab.lib.pagesizes import LETTER, landscape
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle

    options = options or {}
    orientation = options.get("orientation", "Landscape")

    if len(input_paths) != 1:
        raise ValueError("Select exactly one CSV file.")
    rows = _read_csv_rows(input_paths[0])
    if progress:
        progress("Building table...", 0.4)
    if not rows:
        rows = [["(empty file)"]]

    page_size = landscape(LETTER) if orientation == "Landscape" else LETTER
    doc = SimpleDocTemplate(output_path, pagesize=page_size,
                             leftMargin=0.5 * inch, rightMargin=0.5 * inch,
                             topMargin=0.5 * inch, bottomMargin=0.5 * inch)
    table = Table(rows, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2b2d42")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f2f7")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    if progress:
        progress("Writing PDF...", 0.8)
    doc.build([table])
    if progress:
        progress("Done", 1.0)
    return output_path


def excel_to_pdf(input_paths, output_path, options=None, progress=None):
    """Quick fallback renderer (used when LibreOffice isn't installed)."""
    from openpyxl import load_workbook
    from reportlab.lib.pagesizes import LETTER, landscape
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Spacer, Paragraph
    from reportlab.lib.styles import getSampleStyleSheet

    if len(input_paths) != 1:
        raise ValueError("Select exactly one Excel file.")
    if progress:
        progress("Reading workbook...", 0.2)
    wb = load_workbook(input_paths[0], data_only=True)
    styles = getSampleStyleSheet()

    story = []
    sheets = wb.sheetnames
    for si, sheet_name in enumerate(sheets):
        ws = wb[sheet_name]
        if progress:
            progress(f"Rendering sheet '{sheet_name}'", 0.2 + 0.6 * si / max(len(sheets), 1))
        rows = [[("" if c.value is None else str(c.value)) for c in row] for row in ws.iter_rows()]
        if not rows:
            continue
        story.append(Paragraph(sheet_name, styles["Heading2"]))
        table = Table(rows, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2b2d42")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f2f7")]),
        ]))
        story.append(table)
        story.append(Spacer(1, 20))

    if progress:
        progress("Writing PDF...", 0.9)
    doc = SimpleDocTemplate(output_path, pagesize=landscape(LETTER),
                             leftMargin=0.4 * inch, rightMargin=0.4 * inch,
                             topMargin=0.4 * inch, bottomMargin=0.4 * inch)
    doc.build(story or [Paragraph("(empty workbook)", styles["BodyText"])])
    if progress:
        progress("Done", 1.0)
    return output_path


def pdf_to_csv(input_paths, output_path, options=None, progress=None):
    """Extract the first detected table from each page into one CSV."""
    import pdfplumber

    if len(input_paths) != 1:
        raise ValueError("Select exactly one PDF.")

    all_rows = []
    with pdfplumber.open(input_paths[0]) as pdf:
        total = len(pdf.pages)
        for i, page in enumerate(pdf.pages):
            if progress:
                progress(f"Scanning page {i + 1}/{total} for tables", i / max(total, 1))
            for table in page.extract_tables():
                all_rows.extend(table)
                all_rows.append([])  # blank separator row between tables

    if not all_rows:
        raise ValueError("No tables were detected in this PDF. "
                          "(Scanned/image-only PDFs need OCR, which this tool doesn't do yet.)")

    if progress:
        progress("Writing CSV...", 0.95)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for row in all_rows:
            writer.writerow(["" if c is None else c for c in row])
    if progress:
        progress("Done", 1.0)
    return output_path


def csv_to_excel(input_paths, output_path, options=None, progress=None):
    from openpyxl import Workbook

    if len(input_paths) != 1:
        raise ValueError("Select exactly one CSV file.")
    rows = _read_csv_rows(input_paths[0])
    if progress:
        progress("Writing Excel file...", 0.5)
    wb = Workbook()
    ws = wb.active
    for row in rows:
        ws.append(row)
    wb.save(output_path)
    if progress:
        progress("Done", 1.0)
    return output_path


def excel_to_csv(input_paths, output_path, options=None, progress=None):
    from openpyxl import load_workbook

    if len(input_paths) != 1:
        raise ValueError("Select exactly one Excel file.")
    if progress:
        progress("Reading workbook...", 0.3)
    wb = load_workbook(input_paths[0], data_only=True)
    ws = wb[options.get("sheet")] if options and options.get("sheet") else wb.active

    if progress:
        progress("Writing CSV...", 0.8)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for row in ws.iter_rows(values_only=True):
            writer.writerow(["" if c is None else c for c in row])
    if progress:
        progress("Done", 1.0)
    return output_path


def pdf_to_excel(input_paths, output_path, options=None, progress=None):
    """Extract every detected table from a PDF, one sheet per page."""
    import pdfplumber
    from openpyxl import Workbook

    if len(input_paths) != 1:
        raise ValueError("Select exactly one PDF.")

    wb = Workbook()
    wb.remove(wb.active)
    found_any = False

    with pdfplumber.open(input_paths[0]) as pdf:
        total = len(pdf.pages)
        for i, page in enumerate(pdf.pages):
            if progress:
                progress(f"Scanning page {i + 1}/{total} for tables", i / max(total, 1))
            tables = page.extract_tables()
            for ti, table in enumerate(tables):
                found_any = True
                sheet_name = f"Page{i + 1}_T{ti + 1}"[:31]
                ws = wb.create_sheet(sheet_name)
                for row in table:
                    ws.append(["" if c is None else c for c in row])

    if not found_any:
        raise ValueError("No tables were detected in this PDF. "
                          "(Scanned/image-only PDFs need OCR, which this tool doesn't do yet.)")

    if progress:
        progress("Writing Excel file...", 0.95)
    wb.save(output_path)
    if progress:
        progress("Done", 1.0)
    return output_path
