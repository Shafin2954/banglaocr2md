"""PDF loading, per-page digital/scanned classification, and rasterization.

Uses pypdfium2 (Apache-2.0 / BSD-3-Clause), the same PDFium binding that
pdfplumber already depends on for rendering, so the package stays free of
AGPL-licensed dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass

import pypdfium2 as pdfium
from PIL import Image

# Pages with fewer extractable characters than this are treated as scanned
# (image-only) and routed through the OCR path instead of the text layer.
DIGITAL_TEXT_MIN_CHARS = 40


@dataclass
class LoadedPage:
    index: int
    pdf_page: pdfium.PdfPage
    is_digital: bool


def render_page_to_image(page: pdfium.PdfPage, dpi: int = 300) -> Image.Image:
    """Rasterize a PDF page to a PIL RGB image at the given resolution."""
    bitmap = page.render(scale=dpi / 72)
    try:
        return bitmap.to_pil().convert("RGB")
    finally:
        bitmap.close()


def page_is_digital(page: pdfium.PdfPage, min_chars: int = DIGITAL_TEXT_MIN_CHARS) -> bool:
    """Heuristic: a page with a real text layer has extractable characters."""
    textpage = page.get_textpage()
    try:
        text = textpage.get_text_bounded()
    finally:
        textpage.close()
    return len(text.strip()) >= min_chars


def load_pdf(path: str, force_ocr: bool = False) -> tuple[pdfium.PdfDocument, list[LoadedPage]]:
    """Open a PDF and classify each page as digital (has a text layer) or scanned.

    The caller is responsible for closing the returned document.
    """
    doc = pdfium.PdfDocument(path)
    pages = []
    for i in range(len(doc)):
        page = doc[i]
        pages.append(
            LoadedPage(
                index=i,
                pdf_page=page,
                is_digital=(not force_ocr) and page_is_digital(page),
            )
        )
    return doc, pages
