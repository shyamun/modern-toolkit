"""
Populates core.registry.TOOLS. This is the one place to look when adding a
new converter later - import the function, add one Tool(...) entry.
"""
from converters import csv_excel_pdf, image_excel, image_pdf, image_tools
from core.registry import Tool, OptionField, register

from converters import office_pdf


# ------------------------------- Images -----------------------------------

register(Tool(
    id="images_to_pdf", name="Images → PDF", category="Images",
    description="Merge one or more images (JPG, PNG, BMP, WEBP...) into a single PDF.",
    input_exts=[".jpg", ".jpeg", ".png", ".bmp", ".webp", ".gif", ".tiff"],
    input_label="Image files", output_ext=".pdf", multi_input=True,
    run=image_pdf.images_to_pdf,
))

register(Tool(
    id="pdf_to_images", name="PDF → Images", category="Images",
    description="Render every page of a PDF into separate image files.",
    input_exts=[".pdf"], input_label="PDF file", output_ext="",  # output is a folder
    run=image_pdf.pdf_to_images,
    options=[
        OptionField("format", "Format", "choice", ["png", "jpg"], "png"),
        OptionField("dpi", "DPI", "int", default=200),
    ],
))

register(Tool(
    id="convert_image_format", name="Image Format Converter", category="Images",
    description="Convert images between PNG, JPG, WEBP, BMP, GIF and TIFF.",
    input_exts=[".jpg", ".jpeg", ".png", ".bmp", ".webp", ".gif", ".tiff"],
    input_label="Image files", output_ext=".png", multi_input=True,
    run=image_tools.convert_image_format,
    options=[
        OptionField("format", "Target format", "choice",
                    ["png", "jpg", "webp", "bmp", "gif", "tiff"], "png"),
        OptionField("quality", "Quality (jpg/webp)", "int", default=90),
    ],
))

register(Tool(
    id="compress_image", name="Compress / Resize Image", category="Images",
    description="Shrink image file size and/or resize to a maximum dimension, keeping the original format.",
    input_exts=[".jpg", ".jpeg", ".png", ".webp"], input_label="Image files",
    output_ext=".jpg", multi_input=True,
    run=image_tools.compress_resize_image,
    options=[
        OptionField("max_dimension", "Max width/height (px, 0=no resize)", "int", default=1920),
        OptionField("quality", "Quality (1-100)", "int", default=75),
    ],
))

register(Tool(
    id="image_to_excel", name="Image → Excel (OCR)", category="Images",
    description="Extract a table from a photo/screenshot using OCR and save it as an Excel file. "
                 "Works best on clean, well-aligned tables.",
    input_exts=[".jpg", ".jpeg", ".png", ".bmp", ".tiff"], input_label="Image file",
    output_ext=".xlsx",
    run=image_excel.image_to_excel,
    notes="Requires Tesseract OCR installed on your system.",
))


# ---------------------------- Word / PowerPoint -----------------------------

register(Tool(
    id="docx_to_pdf", name="Word → PDF", category="Word & PowerPoint",
    description="Convert a .docx Word document into a PDF.",
    input_exts=[".docx", ".doc"], input_label="Word document", output_ext=".pdf",
    run=office_pdf.docx_to_pdf,
    notes="Uses LibreOffice for exact formatting if installed, otherwise a text-only quick conversion.",
))

register(Tool(
    id="pdf_to_docx", name="PDF → Word", category="Word & PowerPoint",
    description="Extract text from a PDF into an editable Word document.",
    input_exts=[".pdf"], input_label="PDF file", output_ext=".docx",
    run=office_pdf.pdf_to_docx,
    notes="Text only - original layout, images and fonts are not preserved.",
))

register(Tool(
    id="pptx_to_pdf", name="PowerPoint → PDF", category="Word & PowerPoint",
    description="Convert a .pptx slide deck into a PDF.",
    input_exts=[".pptx", ".ppt"], input_label="PowerPoint file", output_ext=".pdf",
    run=office_pdf.pptx_to_pdf,
    notes="Uses LibreOffice for exact formatting if installed, otherwise a text-only quick conversion.",
))

register(Tool(
    id="pdf_to_pptx", name="PDF → PowerPoint", category="Word & PowerPoint",
    description="Turn each PDF page into a slide (rendered as a full-slide image, so layout is exact).",
    input_exts=[".pdf"], input_label="PDF file", output_ext=".pptx",
    run=office_pdf.pdf_to_pptx,
    options=[OptionField("dpi", "Render DPI", "int", default=150)],
    notes="Slides contain page images, not editable text.",
))


# --------------------------------- Excel ------------------------------------

register(Tool(
    id="xlsx_to_pdf", name="Excel → PDF", category="Excel & CSV",
    description="Convert an Excel workbook into a PDF, one table per sheet.",
    input_exts=[".xlsx", ".xls"], input_label="Excel file", output_ext=".pdf",
    run=office_pdf.xlsx_to_pdf,
    notes="Uses LibreOffice for exact formatting if installed, otherwise a quick table render.",
))

register(Tool(
    id="pdf_to_excel", name="PDF → Excel", category="Excel & CSV",
    description="Extract every table found in a PDF into an Excel workbook (one sheet per table).",
    input_exts=[".pdf"], input_label="PDF file", output_ext=".xlsx",
    run=csv_excel_pdf.pdf_to_excel,
    notes="Works on text-based PDFs with visible table grids/columns, not scanned images.",
))

register(Tool(
    id="csv_to_pdf", name="CSV → PDF", category="Excel & CSV",
    description="Render a CSV file as a formatted table in a PDF.",
    input_exts=[".csv"], input_label="CSV file", output_ext=".pdf",
    run=csv_excel_pdf.csv_to_pdf,
    options=[OptionField("orientation", "Page orientation", "choice",
                          ["Landscape", "Portrait"], "Landscape")],
))

register(Tool(
    id="pdf_to_csv", name="PDF → CSV", category="Excel & CSV",
    description="Extract tables found in a PDF into a single CSV file.",
    input_exts=[".pdf"], input_label="PDF file", output_ext=".csv",
    run=csv_excel_pdf.pdf_to_csv,
    notes="Works on text-based PDFs with visible table grids/columns, not scanned images.",
))

register(Tool(
    id="csv_to_excel", name="CSV → Excel", category="Excel & CSV",
    description="Convert a CSV file into an .xlsx Excel workbook.",
    input_exts=[".csv"], input_label="CSV file", output_ext=".xlsx",
    run=csv_excel_pdf.csv_to_excel,
))

register(Tool(
    id="excel_to_csv", name="Excel → CSV", category="Excel & CSV",
    description="Convert the active sheet of an Excel workbook into a CSV file.",
    input_exts=[".xlsx", ".xls"], input_label="Excel file", output_ext=".csv",
    run=csv_excel_pdf.excel_to_csv,
))

register(Tool(
    id="excel_to_image", name="Excel → Image", category="Excel & CSV",
    description="Render an Excel sheet as a PNG image.",
    input_exts=[".xlsx", ".xls"], input_label="Excel file", output_ext=".png",
    run=image_excel.excel_to_image,
    notes="Uses LibreOffice for exact formatting if installed, otherwise a basic grid render.",
))
