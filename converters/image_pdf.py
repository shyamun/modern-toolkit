"""Image <-> PDF conversions."""
import os
from PIL import Image


def images_to_pdf(input_paths, output_path, options=None, progress=None):
    """Merge one or more images into a single multi-page PDF."""
    options = options or {}
    if not input_paths:
        raise ValueError("No input images selected.")

    pages = []
    total = len(input_paths)
    for i, path in enumerate(input_paths):
        if progress:
            progress(f"Loading {os.path.basename(path)}", i / total)
        img = Image.open(path)
        if img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")
        pages.append(img)

    if progress:
        progress("Writing PDF...", 0.95)

    first, rest = pages[0], pages[1:]
    first.save(output_path, save_all=True, append_images=rest)

    if progress:
        progress("Done", 1.0)
    return output_path


def pdf_to_images(input_paths, output_path, options=None, progress=None):
    """
    Render each page of a PDF to an image file. `output_path` is treated as
    a directory (or the basename to derive one from) since a multi-page PDF
    produces multiple images.
    """
    import pymupdf as fitz

    options = options or {}
    fmt = (options.get("format") or "png").lower()
    dpi = int(options.get("dpi") or 200)

    if len(input_paths) != 1:
        raise ValueError("Select exactly one PDF to convert to images.")
    pdf_path = input_paths[0]

    out_dir = output_path
    if os.path.splitext(out_dir)[1]:
        out_dir = os.path.splitext(out_dir)[0]
    os.makedirs(out_dir, exist_ok=True)

    doc = fitz.open(pdf_path)
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    base = os.path.splitext(os.path.basename(pdf_path))[0]
    saved = []
    total = len(doc)
    for i, page in enumerate(doc):
        if progress:
            progress(f"Rendering page {i + 1}/{total}", i / max(total, 1))
        pix = page.get_pixmap(matrix=matrix)
        out_file = os.path.join(out_dir, f"{base}_page{i + 1}.{fmt}")
        pix.save(out_file)
        saved.append(out_file)
    doc.close()

    if progress:
        progress("Done", 1.0)
    return out_dir
