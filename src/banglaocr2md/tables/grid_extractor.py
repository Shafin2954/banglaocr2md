"""Detect ruled (bordered) table grids in a page image and OCR each cell.

This targets scanned/complex pages where no PDF text layer exists. Line
detection is done with OpenCV morphology (find long horizontal/vertical
strokes, intersect them), then each grid cell is cropped and OCR'd
individually -- per-cell OCR is markedly more reliable for Bangla script
than running OCR over the whole table region at once.

Borderless tables (no ruling lines) are not detected here; their text is
still captured by the surrounding page-text OCR pass, just not as a
structured table. See README for this known limitation.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
import pytesseract
from PIL import Image


@dataclass
class DetectedTable:
    bbox: tuple[int, int, int, int]  # x0, y0, x1, y1 in image pixel space
    rows: list[list[str]]


def _cluster(positions: list[int], gap: int = 6) -> list[int]:
    positions = sorted(positions)
    clusters: list[list[int]] = [[positions[0]]]
    for p in positions[1:]:
        if p - clusters[-1][-1] <= gap:
            clusters[-1].append(p)
        else:
            clusters.append([p])
    return [int(round(sum(c) / len(c))) for c in clusters]


def _line_masks(gray: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    bw = cv2.adaptiveThreshold(
        ~gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, -2
    )
    h_size = max(10, bw.shape[1] // 30)
    h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (h_size, 1))
    horiz = cv2.dilate(cv2.erode(bw, h_kernel), h_kernel)

    v_size = max(10, bw.shape[0] // 30)
    v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, v_size))
    vert = cv2.dilate(cv2.erode(bw, v_kernel), v_kernel)
    return horiz, vert


def _grid_lines(mask: np.ndarray, axis: int, min_coverage: float = 0.5) -> list[int]:
    # Summing over `axis` collapses it; the max possible value per remaining
    # index is the mask's size along that same axis (its full run length).
    max_run = mask.shape[axis]
    profile = (mask > 0).sum(axis=axis)
    positions = [i for i, v in enumerate(profile) if v > max_run * min_coverage]
    return _cluster(positions) if positions else []


def detect_tables(
    image: Image.Image,
    lang: str = "ben+eng",
    min_table_width: int = 80,
    min_table_height: int = 40,
    min_rows: int = 2,
    min_cols: int = 2,
) -> list[DetectedTable]:
    """Find ruled tables in `image` and OCR every cell, one region at a time."""
    np_img = np.array(image.convert("RGB"))
    gray = cv2.cvtColor(np_img, cv2.COLOR_RGB2GRAY)
    horiz, vert = _line_masks(gray)
    grid = cv2.bitwise_or(horiz, vert)

    contours, _ = cv2.findContours(grid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    tables: list[DetectedTable] = []

    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if w < min_table_width or h < min_table_height:
            continue

        region_horiz = horiz[y : y + h, x : x + w]
        region_vert = vert[y : y + h, x : x + w]
        row_lines = _grid_lines(region_horiz, axis=1)
        col_lines = _grid_lines(region_vert, axis=0)
        if len(row_lines) < min_rows + 1 or len(col_lines) < min_cols + 1:
            continue

        # Dark pixels that are not ruling lines, to spot blank cells cheaply.
        region_gray = gray[y : y + h, x : x + w]
        lines = cv2.dilate(cv2.bitwise_or(region_horiz, region_vert), np.ones((5, 5), np.uint8))
        grid_ink = (region_gray < 128) & (lines == 0)
        rows: list[list[str]] = []
        for r in range(len(row_lines) - 1):
            row_cells: list[str] = []
            for c in range(len(col_lines) - 1):
                pad = 3
                cx0 = x + col_lines[c] + pad
                cx1 = x + col_lines[c + 1] - pad
                cy0 = y + row_lines[r] + pad
                cy1 = y + row_lines[r + 1] - pad
                if cx1 <= cx0 or cy1 <= cy0:
                    row_cells.append("")
                    continue
                if not grid_ink[cy0 - y : cy1 - y, cx0 - x : cx1 - x].any():
                    # Blank cell: skip the Tesseract run (each one reloads the model).
                    row_cells.append("")
                    continue
                cell_img = image.crop((cx0, cy0, cx1, cy1))
                text = pytesseract.image_to_string(
                    cell_img, lang=lang, config="--psm 7"
                ).strip()
                row_cells.append(text)
            rows.append(row_cells)

        tables.append(DetectedTable(bbox=(x, y, x + w, y + h), rows=rows))

    tables.sort(key=lambda t: t.bbox[1])
    return tables
