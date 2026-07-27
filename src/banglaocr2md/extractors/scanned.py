"""Extraction for scanned/image-only pages: OCR text + OCR'd table grids."""

from __future__ import annotations

from PIL import Image

from banglaocr2md.models import Block, Page, TableBlock
from banglaocr2md.ocr.backend import ocr_page_text
from banglaocr2md.tables.grid_extractor import detect_tables


def extract_scanned_page(
    image: Image.Image,
    page_index: int,
    lang: str = "ben+eng",
    min_confidence: float = 30.0,
) -> Page:
    tables = detect_tables(image, lang=lang)
    table_bboxes = [t.bbox for t in tables]

    text_blocks = ocr_page_text(
        image, lang=lang, exclude_bboxes=table_bboxes, min_confidence=min_confidence
    )

    blocks: list[Block] = list(text_blocks)
    for t in tables:
        if t.rows:
            blocks.append(TableBlock(rows=t.rows, y=float(t.bbox[1]), header=True))

    blocks.sort(key=lambda b: b.y)
    return Page(index=page_index, blocks=blocks, is_digital=False)
