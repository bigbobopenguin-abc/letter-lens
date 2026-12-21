"""Turn uploads (photos or PDFs) into page images the AI can read and the app can preview."""

import io

from PIL import Image, ImageOps

from .config import MAX_PAGES

MAX_SIDE = 1568  # larger pages are shrunk; this is plenty to read a letter


class DocumentError(Exception):
    """A problem with the upload; the message is safe to show."""


def _to_jpeg(img: Image.Image) -> bytes:
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=86)
    return buf.getvalue()


def pdf_pages(raw: bytes) -> tuple[list[bytes], list[str]]:
    """Each PDF page as a JPEG, plus any text layer the PDF already has."""
    import pypdfium2 as pdfium

    try:
        pdf = pdfium.PdfDocument(raw)
    except Exception as e:
        raise DocumentError("This PDF could not be opened.") from e
    if len(pdf) > MAX_PAGES:
        pdf.close()
        raise DocumentError(f"Please add at most {MAX_PAGES} pages at a time.")
    images, texts = [], []
    for i in range(len(pdf)):
        page = pdf[i]
        images.append(_to_jpeg(page.render(scale=2).to_pil()))
        texts.append(page.get_textpage().get_text_range().strip())
    pdf.close()
    return images, texts


def prepare(files: list[tuple[str, bytes]]) -> tuple[list[bytes], list[str]]:
    """Uploads -> (page JPEGs, page text layers). Photos have an empty text layer."""
    images, texts = [], []
    for name, raw in files:
        if name.lower().endswith(".pdf") or raw[:5] == b"%PDF-":
            imgs, txts = pdf_pages(raw)
            images += imgs
            texts += txts
        else:
            try:
                images.append(_to_jpeg(Image.open(io.BytesIO(raw))))
            except Exception as e:
                raise DocumentError(f"“{name}” could not be opened. Please use a JPG, PNG or PDF.") from e
            texts.append("")
    if not images:
        raise DocumentError("Please add a photo or PDF of the letter first.")
    if len(images) > MAX_PAGES:
        raise DocumentError(f"Please add at most {MAX_PAGES} pages at a time.")
    return images, texts
