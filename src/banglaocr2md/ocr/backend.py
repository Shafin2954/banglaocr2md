"""Tesseract-based full-page OCR: word detection, paragraph grouping, heading heuristic.

Table regions are excluded (via `exclude_bboxes`) so their text is only ever
emitted once, through the structured table path in `tables/grid_extractor.py`.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytesseract
from PIL import Image

from banglaocr2md.models import BlockType, TextBlock

BBox = tuple[int, int, int, int]


@dataclass
class _Word:
    text: str
    left: int
    top: int
    height: int
    block_num: int
    par_num: int
    line_num: int


def _overlaps_excluded(box: BBox, excluded: list[BBox], threshold: float = 0.5) -> bool:
    wx0, wy0, wx1, wy1 = box
    area = max(1, (wx1 - wx0) * (wy1 - wy0))
    for tx0, ty0, tx1, ty1 in excluded:
        ix0, iy0 = max(wx0, tx0), max(wy0, ty0)
        ix1, iy1 = min(wx1, tx1), min(wy1, ty1)
        if ix1 > ix0 and iy1 > iy0:
            intersection = (ix1 - ix0) * (iy1 - iy0)
            if intersection / area >= threshold:
                return True
    return False


def ocr_page_text(
    image: Image.Image,
    lang: str = "ben+eng",
    exclude_bboxes: list[BBox] | None = None,
    min_confidence: float = 30.0,
) -> list[TextBlock]:
    """OCR a page image into an ordered list of paragraph/heading TextBlocks."""
    exclude_bboxes = exclude_bboxes or []
    data = pytesseract.image_to_data(image, lang=lang, output_type=pytesseract.Output.DICT)

    words: list[_Word] = []
    for i in range(len(data["text"])):
        text = data["text"][i].strip()
        if not text:
            continue
        try:
            conf = float(data["conf"][i])
        except (ValueError, TypeError):
            conf = -1.0
        if conf < min_confidence:
            continue
        left, top = data["left"][i], data["top"][i]
        width, height = data["width"][i], data["height"][i]
        if _overlaps_excluded((left, top, left + width, top + height), exclude_bboxes):
            continue
        words.append(
            _Word(
                text=text,
                left=left,
                top=top,
                height=height,
                block_num=data["block_num"][i],
                par_num=data["par_num"][i],
                line_num=data["line_num"][i],
            )
        )

    if not words:
        return []

    # Group into paragraphs following Tesseract's own reading order
    # (block_num, par_num), preserving first-seen order.
    paragraphs: dict[tuple[int, int], list[_Word]] = {}
    order: list[tuple[int, int]] = []
    for w in words:
        key = (w.block_num, w.par_num)
        if key not in paragraphs:
            paragraphs[key] = []
            order.append(key)
        paragraphs[key].append(w)

    heights = sorted(w.height for w in words)
    median_height = heights[len(heights) // 2]

    blocks: list[TextBlock] = []
    for key in order:
        pwords = paragraphs[key]
        lines: dict[int, list[_Word]] = {}
        for w in pwords:
            lines.setdefault(w.line_num, []).append(w)
        line_texts = [
            " ".join(w.text for w in sorted(ws, key=lambda w: w.left))
            for ws in lines.values()
        ]
        text = " ".join(line_texts)
        avg_height = sum(w.height for w in pwords) / len(pwords)
        top = min(w.top for w in pwords)

        # Bbox height is noisier than a real font size (Bangla matras/conjuncts
        # push individual word heights around), so the heading ratio is looser
        # than the one used for actual PDF font sizes in extractors/digital.py.
        is_heading = len(lines) == 1 and avg_height >= median_height * 1.15 and len(text) <= 120
        if is_heading:
            if avg_height >= median_height * 1.6:
                level = 1
            elif avg_height >= median_height * 1.35:
                level = 2
            else:
                level = 3
            blocks.append(TextBlock(text=text, y=float(top), type=BlockType.HEADING, level=level))
        else:
            blocks.append(TextBlock(text=text, y=float(top), type=BlockType.PARAGRAPH))

    return blocks
