"""
Helper for driving LibreOffice headless (soffice) to do high-fidelity
conversions between office formats and PDF. Falls back gracefully when
LibreOffice isn't installed - callers should catch SofficeNotFound and
use a pure-Python fallback where one exists.
"""
import os
import shutil
import subprocess
import tempfile
import platform


class SofficeNotFound(Exception):
    """Raised when no LibreOffice / soffice binary can be located."""
    pass


_CANDIDATES = [
    "soffice",
    "libreoffice",
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    "/usr/bin/soffice",
    "/usr/bin/libreoffice",
]

_cached_path = None
_checked = False


def find_soffice():
    """Return a usable path to the soffice binary, or None if not found."""
    global _cached_path, _checked
    if _checked:
        return _cached_path

    _checked = True
    for candidate in _CANDIDATES:
        resolved = shutil.which(candidate) if not os.path.isabs(candidate) else (
            candidate if os.path.exists(candidate) else None
        )
        if resolved:
            _cached_path = resolved
            break
    return _cached_path


def is_available():
    return find_soffice() is not None


def convert_via_soffice(input_path: str, output_dir: str, target_format: str) -> str:
    """
    Convert `input_path` to `target_format` (e.g. 'pdf', 'docx', 'xlsx', 'pptx')
    using LibreOffice headless mode. Returns the path to the converted file.

    Raises SofficeNotFound if LibreOffice isn't installed, or RuntimeError if
    the conversion itself fails.
    """
    binary = find_soffice()
    if not binary:
        raise SofficeNotFound(
            "LibreOffice (soffice) was not found on this system. "
            "Install LibreOffice to enable high-fidelity conversion of this file type, "
            "or use one of the 'quick' fallback tools instead."
        )

    os.makedirs(output_dir, exist_ok=True)

    # LibreOffice needs its own isolated user profile dir when run headlessly
    # in rapid succession, otherwise it can hang waiting on a lock file.
    with tempfile.TemporaryDirectory(prefix="soffice_profile_") as profile_dir:
        profile_url = "file:///" + profile_dir.replace("\\", "/").lstrip("/")
        cmd = [
            binary,
            "--headless",
            "--norestore",
            "--nolockcheck",
            "--nodefault",
            "--nofirststartwizard",
            f"-env:UserInstallation={profile_url}",
            "--convert-to",
            target_format,
            "--outdir",
            output_dir,
            input_path,
        ]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=180,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("LibreOffice conversion timed out after 180s.") from exc

        if proc.returncode != 0:
            raise RuntimeError(
                f"LibreOffice conversion failed (exit {proc.returncode}): "
                f"{proc.stderr.strip() or proc.stdout.strip()}"
            )

    base = os.path.splitext(os.path.basename(input_path))[0]
    expected = os.path.join(output_dir, f"{base}.{target_format}")
    if os.path.exists(expected):
        return expected

    # Occasionally LibreOffice names the output slightly differently; find
    # the newest matching-extension file in the output dir as a fallback.
    candidates = [
        os.path.join(output_dir, f)
        for f in os.listdir(output_dir)
        if f.lower().endswith(f".{target_format.lower()}")
    ]
    if candidates:
        return max(candidates, key=os.path.getmtime)

    raise RuntimeError("LibreOffice reported success but no output file was found.")


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def tesseract_available() -> bool:
    try:
        import pytesseract  # noqa
        subprocess.run(
            [pytesseract.pytesseract.tesseract_cmd, "--version"],
            capture_output=True,
            timeout=10,
        )
        return True
    except Exception:
        return shutil.which("tesseract") is not None
