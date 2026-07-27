"""Extraction for born-digital pages (a real PDF text layer already exists).

This is the fast path: no OCR needed. Text comes straight from the font/glyph
layer via pdfplumber, and ruled/line-based tables are detected with
pdfplumber's native table finder, which is far more accurate than OCR for
tables that already have real text underneath them.
"""

from __future__ import annotations

import statistics

import pdfplumber.page

from banglaocr2md.models import Block, BlockType, Page, TableBlock, TextBlock

BBox = tuple[float, float, float, float]


def _line_key(top: float, tol: float = 3.0) -> int:
    return round(top / tol)


def _word_in_any_bbox(word: dict, bboxes: list[BBox]) -> bool:
    cx = (word["x0"] + word["x1"]) / 2
    cy = (word["top"] + word["bottom"]) / 2
    return any(x0 <= cx <= x1 and top <= cy <= bottom for x0, top, x1, bottom in bboxes)


def extract_digital_page(pdf_page: pdfplumber.page.Page, page_index: int) -> Page:
    tables = pdf_page.find_tables()
    table_bboxes: list[BBox] = [t.bbox for t in tables]

    words = pdf_page.extract_words(extra_attrs=["size"], keep_blank_chars=False)
    words = [w for w in words if not _word_in_any_bbox(w, table_bboxes)]

    blocks: list[Block] = []

    if words:
        median_size = statistics.median(w["size"] for w in words)

        lines: dict[int, list[dict]] = {}
        for w in words:
            lines.setdefault(_line_key(w["top"]), []).append(w)

        line_items = []
        for ws in lines.values():
            ws_sorted = sorted(ws, key=lambda w: w["x0"])
            line_items.append(
                {
                    "top": min(w["top"] for w in ws_sorted),
                    "bottom": max(w["bottom"] for w in ws_sorted),
                    "text": " ".join(w["text"] for w in ws_sorted),
                    "size": max(w["size"] for w in ws_sorted),
                }
            )
        line_items.sort(key=lambda li: li["top"])

        heights = [li["bottom"] - li["top"] for li in line_items]
        median_height = statistics.median(heights) if heights else 12.0
        gap_threshold = median_height * 0.6

        paragraphs = [[line_items[0]]]
        for prev, cur in zip(line_items, line_items[1:]):
            gap = cur["top"] - prev["bottom"]
            same_size = abs(cur["size"] - prev["size"]) < 1.0
            if gap <= gap_threshold and same_size:
                paragraphs[-1].append(cur)
            else:
                paragraphs.append([cur])

        for para in paragraphs:
            text = " ".join(li["text"] for li in para)
            top = para[0]["top"]
            size = max(li["size"] for li in para)
            is_heading = len(para) == 1 and size >= median_size * 1.3 and len(text) <= 120
            if is_heading:
                if size >= median_size * 1.8:
                    level = 1
                elif size >= median_size * 1.5:
                    level = 2
                else:
                    level = 3
                blocks.append(TextBlock(text=text, y=top, type=BlockType.HEADING, level=level))
            else:
                blocks.append(TextBlock(text=text, y=top, type=BlockType.PARAGRAPH))

    for t in tables:
        rows = [[cell if cell is not None else "" for cell in row] for row in t.extract()]
        if rows:
            blocks.append(TableBlock(rows=rows, y=t.bbox[1], header=True))

    blocks.sort(key=lambda b: b.y)
    return Page(index=page_index, blocks=blocks, is_digital=True)
