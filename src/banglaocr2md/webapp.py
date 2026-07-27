"""Minimal web UI: upload a PDF, get back Markdown.

Run with: uvicorn banglaocr2md.webapp:app --reload
Requires the optional 'web' extra: pip install "banglaocr2md[web]"
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse, PlainTextResponse

from banglaocr2md.pipeline import ConvertOptions, convert_pdf_to_markdown

app = FastAPI(title="banglaocr2md")

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>banglaocr2md</title>
<style>
  body {{ font-family: system-ui, sans-serif; max-width: 720px; margin: 40px auto; padding: 0 16px; }}
  h1 {{ font-size: 1.4rem; }}
  form {{ display: flex; flex-direction: column; gap: 12px; margin: 24px 0; }}
  label {{ font-size: 0.9rem; }}
  textarea {{ width: 100%; height: 400px; font-family: ui-monospace, monospace; white-space: pre-wrap; }}
  .row {{ display: flex; gap: 16px; align-items: center; }}
</style>
</head>
<body>
<h1>banglaocr2md &mdash; Bangla PDF to Markdown</h1>
<p>Upload a PDF (digital or scanned). Text pages are read directly; scanned pages are OCR'd with Tesseract (ben+eng), including table structure.</p>
<form method="post" action="/convert" enctype="multipart/form-data">
  <input type="file" name="file" accept="application/pdf" required>
  <div class="row">
    <label>OCR language <input type="text" name="lang" value="ben+eng" size="10"></label>
    <label>DPI <input type="number" name="dpi" value="300" size="4"></label>
    <label><input type="checkbox" name="force_ocr" value="true"> Force OCR every page</label>
  </div>
  <button type="submit">Convert to Markdown</button>
</form>
{result}
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return PAGE.format(result="")


@app.post("/convert", response_class=HTMLResponse)
async def convert(
    file: UploadFile = File(...),
    lang: str = Form("ben+eng"),
    dpi: int = Form(300),
    force_ocr: bool = Form(False),
) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        pdf_path = Path(tmp) / (file.filename or "upload.pdf")
        pdf_path.write_bytes(await file.read())

        options = ConvertOptions(lang=lang, dpi=dpi, force_ocr=force_ocr)
        markdown = convert_pdf_to_markdown(str(pdf_path), options)

    escaped = markdown.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    result = f"<h2>Result</h2><textarea readonly>{escaped}</textarea>"
    return PAGE.format(result=result)


@app.post("/convert.md", response_class=PlainTextResponse)
async def convert_raw(
    file: UploadFile = File(...),
    lang: str = Form("ben+eng"),
    dpi: int = Form(300),
    force_ocr: bool = Form(False),
) -> str:
    """Same conversion, returned as plain Markdown text (for scripting/curl)."""
    with tempfile.TemporaryDirectory() as tmp:
        pdf_path = Path(tmp) / (file.filename or "upload.pdf")
        pdf_path.write_bytes(await file.read())

        options = ConvertOptions(lang=lang, dpi=dpi, force_ocr=force_ocr)
        return convert_pdf_to_markdown(str(pdf_path), options)
