"""Generate synthetic Bangla PDFs used by the test suite.

`make_digital_pdf` builds a real born-digital PDF (embedded text layer,
vector-ruled table) via reportlab. `make_scanned_pdf` rasterizes a page with
PIL and embeds it as a flat image with no text layer at all, forcing the
OCR path end-to-end -- the closest thing to a real scanned document we can
generate deterministically for tests.
"""

from __future__ import annotations

from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

FONT_PATH = Path(__file__).parent / "fonts" / "Lohit-Bengali.ttf"
FONT_NAME = "LohitBengaliTest"


def make_digital_pdf(path: str) -> None:
    if FONT_NAME not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(FONT_NAME, str(FONT_PATH)))

    doc = SimpleDocTemplate(path, pagesize=A4)
    h1 = ParagraphStyle("h1", fontName=FONT_NAME, fontSize=20, leading=24)
    body = ParagraphStyle("body", fontName=FONT_NAME, fontSize=12, leading=18)

    story = [
        Paragraph("বাংলাদেশের ইতিহাস", h1),
        Spacer(1, 10),
        Paragraph(
            "বাংলাদেশ দক্ষিণ এশিয়ার একটি দেশ। এই দেশের রাজধানী ঢাকা। "
            "এখানে অনেক মানুষ বাস করে এবং এটি একটি সুন্দর দেশ।",
            body,
        ),
        Spacer(1, 14),
        Paragraph("জেলাভিত্তিক জনসংখ্যা", h1),
        Spacer(1, 8),
        Table(
            [
                ["জেলা", "জনসংখ্যা", "আয়তন"],
                ["ঢাকা", "২,২০,০০,০০০", "১,৪৬৩"],
                ["চট্টগ্রাম", "৭৭,০০,০০০", "৫,২৮২"],
                ["খুলনা", "২৩,০০,০০০", "৪,৩৯৫"],
            ],
            style=TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 1, colors.black),
                    ("FONTNAME", (0, 0), (-1, -1), FONT_NAME),
                    ("FONTSIZE", (0, 0), (-1, -1), 11),
                ]
            ),
        ),
        PageBreak(),
        Paragraph("দ্বিতীয় পৃষ্ঠা", h1),
        Spacer(1, 10),
        Paragraph("এটি দ্বিতীয় পৃষ্ঠার একটি অনুচ্ছেদ। এই পৃষ্ঠায় কোনো সারণি নেই।", body),
    ]
    doc.build(story)


def _draw_scanned_page() -> Image.Image:
    width, height = 1700, 2200
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    h1_font = ImageFont.truetype(str(FONT_PATH), 48)
    body_font = ImageFont.truetype(str(FONT_PATH), 32)

    y = 100
    draw.text((100, y), "স্ক্যান করা নথির শিরোনাম", font=h1_font, fill="black")
    y += 100
    paragraph = "এই পাতাটি একটি স্ক্যান করা নথির অনুকরণ। এখানে কোনো টেক্সট স্তর নেই।"
    draw.text((100, y), paragraph, font=body_font, fill="black")
    y += 140

    rows = [
        ["পণ্য", "মূল্য", "পরিমাণ"],
        ["চাল", "৬৫ টাকা", "১০ কেজি"],
        ["ডাল", "১২০ টাকা", "৫ কেজি"],
        ["তেল", "১৮৫ টাকা", "২ লিটার"],
    ]
    col_x = [100, 700, 1200, 1600]
    row_h = 90
    top = y + 60
    for r in range(len(rows) + 1):
        yy = top + r * row_h
        draw.line([(col_x[0], yy), (col_x[-1], yy)], fill="black", width=3)
    for x in col_x:
        draw.line([(x, top), (x, top + len(rows) * row_h)], fill="black", width=3)
    for r, row in enumerate(rows):
        yy = top + r * row_h
        for c, text in enumerate(row):
            draw.text((col_x[c] + 20, yy + 25), text, font=body_font, fill="black")

    return img


def make_scanned_pdf(path: str) -> None:
    image = _draw_scanned_page()
    tmp_png = str(Path(path).with_suffix(".page.png"))
    image.save(tmp_png)

    dpi = 200
    width_pt = image.width * 72 / dpi
    height_pt = image.height * 72 / dpi

    doc = fitz.open()
    page = doc.new_page(width=width_pt, height=height_pt)
    page.insert_image(page.rect, filename=tmp_png)
    doc.save(path)
    doc.close()
    Path(tmp_png).unlink(missing_ok=True)
