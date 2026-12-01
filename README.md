# Modern File Toolkit

A single Python desktop app with a modern GUI ([CustomTkinter](https://github.com/TomSchimansky/CustomTkinter))
bundling file-conversion tools and a YouTube/Instagram downloader.

## Included tools

**Images**
- Images → PDF (merge multiple images into one PDF)
- PDF → Images (each page as PNG/JPG)
- Image format converter (PNG/JPG/WEBP/BMP/GIF/TIFF)
- Compress / resize images
- Image → Excel (OCR table extraction)

**Word & PowerPoint**
- Word → PDF / PDF → Word
- PowerPoint → PDF / PDF → PowerPoint

**Excel & CSV**
- Excel → PDF / PDF → Excel
- CSV → PDF / PDF → CSV
- CSV → Excel / Excel → CSV
- Excel → Image

**Downloaders**
- YouTube video/audio downloader
- Instagram video/reel/post downloader

(Both downloaders use the same engine - just paste any supported URL. "I will add more later" tools slot
straight into `core/tools_setup.py` - see below.)

## Setup

1. Install Python 3.9+.
2. Install Python dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. **Optional but recommended** system tools (the app works without them, using lower-fidelity fallbacks,
   and tells you on the Home screen which ones it found):

   | Tool | Enables | Install |
   |---|---|---|
   | **LibreOffice** | Pixel-perfect Word/PowerPoint/Excel ↔ PDF | Windows/Mac: libreoffice.org · Linux: `sudo apt install libreoffice` |
   | **ffmpeg** | MP3 extraction + best-quality merged video downloads | Windows: ffmpeg.org (add to PATH) · Linux: `sudo apt install ffmpeg` · Mac: `brew install ffmpeg` |
   | **Tesseract OCR** | Image → Excel table extraction | Windows: [UB-Mannheim build](https://github.com/UB-Mannheim/tesseract/wiki) · Linux: `sudo apt install tesseract-ocr` · Mac: `brew install tesseract` |

4. Run it:

   ```bash
   python main.py
   ```

## Notes on quality/fallbacks

- Word/PowerPoint/Excel → PDF use LibreOffice headless when available (identical to "Save As PDF" in the
  real app). Without LibreOffice, a text-only quick fallback is used instead and clearly labeled as such.
- PDF → Word is text-only (no original layout/images).
- PDF → PowerPoint renders each page as a slide image (exact visual layout, but text isn't editable).
- PDF → CSV/Excel only works on PDFs with real, selectable text tables - not scanned/photographed pages.
- Image → Excel (OCR) guesses columns from spacing in the OCR output; review the result on messy tables.
- The downloader needs a normal internet connection.

### Downloader troubleshooting

- **Instagram "login required / rate-limit reached"**: Instagram now demands a logged-in session for
  almost everything. On the downloader page, open **Login / cookies** and pick the browser you're
  logged into Instagram with (fully close that browser first - it locks its cookie file while running).
  Same fix applies to private/age-restricted YouTube videos.
- **YouTube "HTTP Error 403: Forbidden"**: YouTube periodically changes its internals and breaks yt-dlp
  for a day or two until it's patched upstream. The app already retries a few different player clients
  automatically; if it still fails, run `pip install -U yt-dlp` and try again - this fixes the large
  majority of 403 reports.

## Adding more tools later

Everything is registry-driven, so adding a new converter is two steps:

1. Write a function in `converters/<something>.py` with the signature
   `def my_tool(input_paths: list[str], output_path: str, options: dict, progress) -> str`.
2. Add one `register(Tool(...))` call for it in `core/tools_setup.py`.

The sidebar, the generic conversion page (file pickers, options, progress bar, run button) and the Home
screen tile all pick it up automatically - no GUI code needed.

## Project layout

```
main.py                     entry point
core/
  registry.py                Tool/OptionField dataclasses + TOOLS list
  tools_setup.py              registers every tool (edit this to add more)
  soffice.py                  LibreOffice / ffmpeg / tesseract detection helpers
  workers.py                   background-thread runner so the GUI never freezes
converters/                  one module per conversion family
downloaders/
  media_downloader.py          yt-dlp wrapper for YouTube/Instagram
gui/
  app.py                       main window + sidebar
  tool_frame.py                generic page rendered from a Tool spec
  downloader_frame.py          YouTube/Instagram page
  home_frame.py                landing page / tool grid
  theme.py                      colors & fonts
```
