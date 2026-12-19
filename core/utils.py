# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shared validation, safe output paths and formatting helpers."""
from pathlib import Path
import os
import re
import tempfile
from PIL import Image

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
MAX_PIXELS = 20_000_000  # Bound working memory on low-RAM computers.
MAX_PDF_PAGES = 2000

def validate_image(path):
    """Check the path, format, dimensions and image integrity."""
    with Image.open(path) as image:
        if image.width * image.height > MAX_PIXELS:
            raise ValueError("Image exceeds the 20 megapixel safety limit; resize it first.")
        if image.format not in {"JPEG", "PNG", "WEBP", "BMP", "TIFF"}:
            raise ValueError("Unsupported image format.")
        image.verify()
    return True

def validate_pdf(path):
    """Check whether the file opens as a PDF."""
    import fitz
    with fitz.open(str(path)) as doc:
        if not doc.is_pdf or not doc.page_count:
            raise ValueError("Not a valid non-empty PDF.")
        if doc.page_count > MAX_PDF_PAGES:
            raise ValueError("PDF exceeds 2,000 pages. Split it into smaller files first.")
    return True

def get_file_size_kb(path):
    """Return size in KiB (1 KB in the app = 1024 bytes)."""
    return Path(path).stat().st_size / 1024

def safe_filename(name):
    """Sanitize a Windows-compatible file name or stem."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(name)).strip(" .")[:160]
    if not name:
        name = "output"
    if name.split(".")[0].upper() in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}:
        name = "_" + name
    return name

def create_output_dir(path):
    """Create the requested output directory and return its Path."""
    folder = Path(path).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    if not folder.is_dir():
        raise ValueError("Choose a valid output folder.")
    return folder

def unique_path(folder, name):
    """Choose a fresh filename without overwriting source or past outputs."""
    folder = create_output_dir(folder)
    path = folder / safe_filename(name)
    base, ext = path.stem, path.suffix
    counter = 2
    while path.exists():
        path = folder / f"{base}_{counter}{ext}"
        counter += 1
    return path

def format_bytes(size):
    """Format a byte count for display."""
    if size < 1024: return f"{size:,} B"
    if size < 1024**2: return f"{size/1024:,.1f} KB"
    return f"{size/1024**2:,.2f} MB"

def parse_pages(spec, total, allow_duplicates=False):
    """Parse 1-based pages/ranges such as 3,1-2,5 into zero-based indexes."""
    if not str(spec).strip():
        raise ValueError("Enter pages, e.g. 1,3-5.")
    indexes = []
    for item in str(spec).split(","):
        item = item.strip()
        m = re.fullmatch(r"(\d+)\s*(?:-\s*(\d+))?", item)
        if not m: raise ValueError(f"Invalid page range: {item}")
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        if not (1 <= a <= total and 1 <= b <= total):
            raise ValueError(f"Page number must be between 1 and {total}.")
        step = 1 if b >= a else -1
        indexes.extend(range(a-1,b-1+step,step))
        if len(indexes) > total * 4:
            raise ValueError("Too many page selections.")
    if not allow_duplicates and len(set(indexes)) != len(indexes):
        raise ValueError("Page selection contains duplicates.")
    return indexes

def show_error(parent, message):
    """Show a friendly Qt error dialog."""
    from PyQt5.QtWidgets import QMessageBox
    QMessageBox.warning(parent, "FormReady", str(message))

def show_success(parent, message):
    """Show a friendly Qt confirmation dialog."""
    from PyQt5.QtWidgets import QMessageBox
    QMessageBox.information(parent, "FormReady", str(message))

def atomic_write(path, payload):
    """Write bytes atomically; avoid partially written output files."""
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"Output already exists: {path.name}")
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,prefix=".formready-",suffix=".part",delete=False) as stream:
            temp=Path(stream.name)
            stream.write(payload)
        if path.exists(): raise FileExistsError(f"Output already exists: {path.name}")
        os.replace(temp, path)
    finally:
        if temp is not None and temp.exists(): temp.unlink()
    return path
