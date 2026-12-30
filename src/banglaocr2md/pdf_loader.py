"""PDF loading, per-page digital/scanned classification, and rasterization.

Uses pypdfium2 (Apache-2.0 / BSD-3-Clause), the same PDFium binding that
pdfplumber already depends on for rendering, so the package stays free of
AGPL-licensed dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass

import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_c
from PIL import Image

# Pages with fewer extractable characters than this are treated as scanned
# (image-only) and routed through the OCR path instead of the text layer.
DIGITAL_TEXT_MIN_CHARS = 40

# A page whose images cover at least this share of the page is a scan. If its
# text is mostly invisible, that text is an OCR layer added by a scanner app,
# usually English-only, which turns Bangla into Latin gibberish. Such pages are
# OCR'd again from the image.
SCAN_IMAGE_COVERAGE = 0.85
INVISIBLE_TEXT_SHARE = 0.5
BENGALI_RANGE = ("\u0980", "\u09ff")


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


def _image_coverage(page: pdfium.PdfPage) -> float:
    """Share of the page area covered by its largest image."""
    width, height = page.get_size()
    page_area = max(1.0, width * height)
    best = 0.0
    for obj in page.get_objects(filter=[pdfium_c.FPDF_PAGEOBJ_IMAGE], max_depth=3):
        left, bottom, right, top = obj.get_bounds()
        w = max(0.0, min(right, width) - max(left, 0.0))
        h = max(0.0, min(top, height) - max(bottom, 0.0))
        best = max(best, (w * h) / page_area)
    return best


def _invisible_text_share(page: pdfium.PdfPage) -> float:
    """Share of the page's text objects drawn in invisible render mode."""
    total = invisible = 0
    for obj in page.get_objects(filter=[pdfium_c.FPDF_PAGEOBJ_TEXT], max_depth=3):
        total += 1
        if pdfium_c.FPDFTextObj_GetTextRenderMode(obj.raw) == pdfium_c.FPDF_TEXTRENDERMODE_INVISIBLE:
            invisible += 1
    return invisible / total if total else 0.0


def _has_bengali(text: str) -> bool:
    lo, hi = BENGALI_RANGE
    return any(lo <= ch <= hi for ch in text)


def page_is_scan_with_ocr_layer(page: pdfium.PdfPage, lang: str = "ben+eng") -> bool:
    """A scanned page that carries some other program's OCR text.

    True when an image covers almost the whole page and either the text is
    mostly invisible (a typical "searchable PDF") or Bangla OCR was asked for
    but the text layer has no Bangla letters at all.
    """
    if _image_coverage(page) < SCAN_IMAGE_COVERAGE:
        return False
    if _invisible_text_share(page) >= INVISIBLE_TEXT_SHARE:
        return True
    if "ben" in lang:
        textpage = page.get_textpage()
        try:
            text = textpage.get_text_bounded()
        finally:
            textpage.close()
        return not _has_bengali(text)
    return False


def load_pdf(path: str, force_ocr: bool = False, lang: str = "ben+eng") -> tuple[pdfium.PdfDocument, list[LoadedPage]]:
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
                is_digital=(
                    not force_ocr
                    and page_is_digital(page)
                    and not page_is_scan_with_ocr_layer(page, lang)
                ),
            )
        )
    return doc, pages
