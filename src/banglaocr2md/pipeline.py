"""Top-level orchestration: PDF path in, Markdown string out."""

from __future__ import annotations

from dataclasses import dataclass

import pdfplumber

from banglaocr2md.extractors.digital import extract_digital_page
from banglaocr2md.extractors.scanned import extract_scanned_page
from banglaocr2md.markdown.builder import build_markdown
from banglaocr2md.models import Document
from banglaocr2md.pdf_loader import load_pdf, render_page_to_image


@dataclass
class ConvertOptions:
    lang: str = "ben+eng"
    dpi: int = 300
    force_ocr: bool = False
    page_separators: bool = False
    min_confidence: float = 30.0


def convert_pdf_to_markdown(path: str, options: ConvertOptions | None = None) -> str:
    """Convert a PDF (digital, scanned, or a mix of both, page by page) to Markdown."""
    options = options or ConvertOptions()
    fitz_doc, loaded_pages = load_pdf(path, force_ocr=options.force_ocr)

    document = Document(source=path)
    try:
        needs_plumber = any(p.is_digital for p in loaded_pages)
        plumber_doc = pdfplumber.open(path) if needs_plumber else None
        try:
            for lp in loaded_pages:
                if lp.is_digital:
                    page = extract_digital_page(plumber_doc.pages[lp.index], lp.index)
                else:
                    image = render_page_to_image(lp.fitz_page, dpi=options.dpi)
                    page = extract_scanned_page(
                        image,
                        lp.index,
                        lang=options.lang,
                        min_confidence=options.min_confidence,
                    )
                document.pages.append(page)
        finally:
            if plumber_doc is not None:
                plumber_doc.close()
    finally:
        fitz_doc.close()

    return build_markdown(document, page_separators=options.page_separators)
