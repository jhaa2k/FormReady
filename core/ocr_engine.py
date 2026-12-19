# SPDX-License-Identifier: AGPL-3.0-or-later
"""Optional Tesseract OCR; all recognition happens locally."""
from pathlib import Path
import shutil
from .utils import atomic_write
from .image_engine import _load
from .pdf_engine import _open, _render
from PIL import Image

def recognize(input_path, output_path, language="eng", tesseract_path=""):
    """Extract text from a photo or PDF, using an existing local Tesseract installation."""
    try: import pytesseract
    except ImportError as exc: raise RuntimeError("Install the optional OCR dependencies from requirements.txt.") from exc
    executable=tesseract_path.strip() or shutil.which("tesseract")
    if not executable:
        candidate=Path("C:/Program Files/Tesseract-OCR/tesseract.exe")
        if candidate.exists(): executable=str(candidate)
    if not executable: raise RuntimeError("Install Tesseract OCR locally and set its executable path.")
    pytesseract.pytesseract.tesseract_cmd=str(executable)
    available=pytesseract.get_languages(config="")
    languages=language.split("+")
    if any(code not in available for code in languages):
        raise ValueError(f"Missing OCR language data ({language}). Install the corresponding Tesseract traineddata.")
    parts=[]
    if Path(input_path).suffix.lower()==".pdf":
        with _open(input_path) as doc:
            for i,page in enumerate(doc,1):
                text=page.get_text().strip()
                if not text:
                    pix=_render(page,180)
                    image=Image.frombytes("RGB",(pix.width,pix.height),pix.samples); del pix
                    text=pytesseract.image_to_string(image,lang=language,timeout=120).strip()
                parts.append(f"--- Page {i} ---\n{text}")
    else: parts.append(pytesseract.image_to_string(_load(input_path),lang=language,timeout=120))
    return atomic_write(output_path,"\n\n".join(parts).encode("utf-8"))
