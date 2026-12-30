"""Scans with another program's OCR text layer must be OCR'd again, not trusted."""

from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from banglaocr2md.pdf_loader import load_pdf

JUNK = ["{qeqlsfr qtiqlrqt q-<-sl-{", "sffir {rqt mni qHf<ths, elr{(t(qt", "o8.oo.oooo.ooo.8eo.e oooh"]


def _scan_pdf(path, tmp_path, render_mode):
    img_path = tmp_path / "page.png"
    img = Image.new("L", (1240, 1754), 255)
    ImageDraw.Draw(img).rectangle([100, 100, 1100, 300], outline=0, width=4)
    img.save(img_path)
    c = canvas.Canvas(str(path), pagesize=A4)
    c.drawImage(str(img_path), 0, 0, *A4)
    text = c.beginText(60, 760)
    text.setTextRenderMode(render_mode)
    text.setFont("Helvetica", 12)
    for line in JUNK:
        text.textLine(line)
    c.drawText(text)
    c.showPage()
    c.save()


def test_scan_with_invisible_ocr_layer_is_ocrd(tmp_path):
    pdf = tmp_path / "scan.pdf"
    _scan_pdf(pdf, tmp_path, render_mode=3)
    doc, pages = load_pdf(str(pdf), lang="eng")
    try:
        assert [p.is_digital for p in pages] == [False]
    finally:
        doc.close()


def test_scan_with_visible_latin_layer_is_ocrd_for_bangla(tmp_path):
    pdf = tmp_path / "scan.pdf"
    _scan_pdf(pdf, tmp_path, render_mode=0)
    doc, pages = load_pdf(str(pdf), lang="ben+eng")
    try:
        assert [p.is_digital for p in pages] == [False]
    finally:
        doc.close()


def test_scan_with_visible_text_kept_for_english(tmp_path):
    pdf = tmp_path / "scan.pdf"
    _scan_pdf(pdf, tmp_path, render_mode=0)
    doc, pages = load_pdf(str(pdf), lang="eng")
    try:
        assert [p.is_digital for p in pages] == [True]
    finally:
        doc.close()


def test_born_digital_bangla_stays_digital(digital_pdf):
    doc, pages = load_pdf(digital_pdf, lang="ben+eng")
    try:
        assert all(p.is_digital for p in pages)
    finally:
        doc.close()
