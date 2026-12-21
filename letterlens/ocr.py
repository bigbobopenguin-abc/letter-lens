"""Read text from page images on our own server (Tesseract), so photos never go to the AI.

PDFs that already contain text use that text directly. Photos are read with Tesseract.
"""

import io
import shutil
import os
import sys
from pathlib import Path

# Windows development environment: use a private Tesseract installation if available.
_portable = Path(sys.prefix) / "ocr"
if os.name == "nt" and not shutil.which("tesseract") and (_portable / "tesseract.exe").is_file():
    os.environ["PATH"] = str(_portable) + os.pathsep + os.environ.get("PATH", "")

from PIL import Image, ImageOps

OCR_LANG = {"en": "eng", "zh": "eng+chi_sim", "ms": "eng+msa", "ta": "eng+tam"}
MIN_TEXT_LAYER = 40     # characters; shorter PDF text layers are treated as scans
LOW_CONFIDENCE = 70     # below this, the reading (and so the masking) needs a human look


class OCRError(Exception):
    """A problem reading text; the message is safe to show."""


def available() -> bool:
    return shutil.which("tesseract") is not None


def _langs(lang: str) -> str:
    import pytesseract

    have = set(pytesseract.get_languages(config=""))
    return "+".join(code for code in OCR_LANG.get(lang, "eng").split("+") if code in have) or "eng"


def read_page(image: bytes, text_layer: str, lang: str) -> dict:
    """-> {"text", "method": "pdf_text" | "ocr", "confidence": 0-100}"""
    if len(text_layer.strip()) >= MIN_TEXT_LAYER:
        return {"text": text_layer.strip(), "method": "pdf_text", "confidence": 100.0}
    if not available():
        raise OCRError("Text reading (OCR) is not installed on this server, so photos cannot be read. "
                       "PDFs that contain text still work.")
    import pytesseract

    img = ImageOps.autocontrast(ImageOps.grayscale(Image.open(io.BytesIO(image))))
    if img.width < 1500:  # small photos read better when enlarged
        scale = 1500 / img.width
        img = img.resize((1500, int(img.height * scale)))
    langs = _langs(lang)
    try:
        text = pytesseract.image_to_string(img, lang=langs)
        data = pytesseract.image_to_data(img, lang=langs, output_type=pytesseract.Output.DICT)
    except Exception as e:
        raise OCRError("The text in this photo could not be read. Please try a clearer photo.") from e
    confs = [float(c) for c, w in zip(data["conf"], data["text"]) if w.strip() and float(c) >= 0]
    confidence = sum(confs) / len(confs) if confs else 0.0
    return {"text": text.strip(), "method": "ocr", "confidence": round(confidence, 1)}
