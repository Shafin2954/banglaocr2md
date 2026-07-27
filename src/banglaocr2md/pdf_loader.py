"""PDF loading, per-page digital/scanned classification, and rasterization."""

from __future__ import annotations

from dataclasses import dataclass

import fitz  # PyMuPDF
from PIL import Image

# Pages with fewer extractable characters than this are treated as scanned
# (image-only) and routed through the OCR path instead of the text layer.
DIGITAL_TEXT_MIN_CHARS = 40


@dataclass
class LoadedPage:
    index: int
    fitz_page: fitz.Page
    is_digital: bool


def render_page_to_image(page: fitz.Page, dpi: int = 300) -> Image.Image:
    """Rasterize a PDF page to a PIL RGB image at the given resolution."""
    zoom = dpi / 72
    matrix = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=matrix, alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def page_is_digital(page: fitz.Page, min_chars: int = DIGITAL_TEXT_MIN_CHARS) -> bool:
    """Heuristic: a page with a real text layer has extractable characters."""
    return len(page.get_text("text").strip()) >= min_chars


def load_pdf(path: str, force_ocr: bool = False) -> tuple[fitz.Document, list[LoadedPage]]:
    """Open a PDF and classify each page as digital (has a text layer) or scanned.

    The caller is responsible for closing the returned fitz.Document.
    """
    doc = fitz.open(path)
    pages = [
        LoadedPage(
            index=i,
            fitz_page=page,
            is_digital=(not force_ocr) and page_is_digital(page),
        )
        for i, page in enumerate(doc)
    ]
    return doc, pages
