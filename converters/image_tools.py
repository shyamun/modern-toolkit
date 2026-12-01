"""Standalone image format conversion, compression, and resizing."""
import os
from PIL import Image


def convert_image_format(input_paths, output_path, options=None, progress=None):
    """
    Convert one or more images to a different format (png/jpg/webp/bmp/gif/tiff).
    If multiple inputs are given, `output_path` is treated as a destination
    directory; if one input is given, `output_path` is the exact output file.
    """
    options = options or {}
    target_fmt = (options.get("format") or "png").lower()
    quality = int(options.get("quality") or 90)

    ext_map = {"jpg": "JPEG", "jpeg": "JPEG", "png": "PNG", "webp": "WEBP",
               "bmp": "BMP", "gif": "GIF", "tiff": "TIFF"}
    pillow_fmt = ext_map.get(target_fmt, target_fmt.upper())

    multi = len(input_paths) > 1
    out_dir = None
    if multi:
        out_dir = output_path if not os.path.splitext(output_path)[1] else os.path.splitext(output_path)[0]
        os.makedirs(out_dir, exist_ok=True)

    total = len(input_paths)
    last_out = None
    for i, path in enumerate(input_paths):
        if progress:
            progress(f"Converting {os.path.basename(path)}", i / total)
        img = Image.open(path)
        if pillow_fmt == "JPEG" and img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")

        if multi:
            base = os.path.splitext(os.path.basename(path))[0]
            out_file = os.path.join(out_dir, f"{base}.{target_fmt}")
        else:
            out_file = output_path

        save_kwargs = {}
        if pillow_fmt in ("JPEG", "WEBP"):
            save_kwargs["quality"] = quality
        img.save(out_file, pillow_fmt, **save_kwargs)
        last_out = out_file

    if progress:
        progress("Done", 1.0)
    return out_dir or last_out


def compress_resize_image(input_paths, output_path, options=None, progress=None):
    """Resize (by max dimension) and/or compress images, keeping their format."""
    options = options or {}
    max_dim = int(options.get("max_dimension") or 0)  # 0 = no resize
    quality = int(options.get("quality") or 75)

    multi = len(input_paths) > 1
    out_dir = None
    if multi:
        out_dir = output_path if not os.path.splitext(output_path)[1] else os.path.splitext(output_path)[0]
        os.makedirs(out_dir, exist_ok=True)

    total = len(input_paths)
    last_out = None
    for i, path in enumerate(input_paths):
        if progress:
            progress(f"Processing {os.path.basename(path)}", i / total)
        img = Image.open(path)
        orig_fmt = img.format or "JPEG"

        if max_dim and max(img.size) > max_dim:
            ratio = max_dim / max(img.size)
            new_size = (max(1, int(img.width * ratio)), max(1, int(img.height * ratio)))
            img = img.resize(new_size, Image.LANCZOS)

        if multi:
            out_file = os.path.join(out_dir, os.path.basename(path))
        else:
            out_file = output_path

        save_kwargs = {}
        fmt_for_save = orig_fmt
        if orig_fmt in ("JPEG", "WEBP"):
            save_kwargs["quality"] = quality
            save_kwargs["optimize"] = True
            if orig_fmt == "JPEG" and img.mode in ("RGBA", "P", "LA"):
                img = img.convert("RGB")
        elif orig_fmt == "PNG":
            save_kwargs["optimize"] = True

        img.save(out_file, fmt_for_save, **save_kwargs)
        last_out = out_file

    if progress:
        progress("Done", 1.0)
    return out_dir or last_out
