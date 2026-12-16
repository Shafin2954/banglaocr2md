# banglaocr2md

Turn complex Bangla (or mixed Bangla/English) PDFs into clean Markdown — including tables — whether the PDF has a real text layer or is a scanned image.

## How it works

Each page is classified and routed independently, so a single PDF can mix digital and scanned pages:

```
PDF
 ├─ page has a text layer? ──yes──▶ digital path
 │                                   • pdfplumber reads the real text + font sizes
 │                                   • ruled tables found via pdfplumber's line-based
 │                                     table finder (exact text, no OCR needed)
 │                                   • font-size heuristic promotes short lines to headings
 │
 └─ no text layer (scanned) ──▶ OCR path
                                     • page rasterized at configurable DPI
                                     • OpenCV grid detection finds ruled tables,
                                       each cell OCR'd individually with Tesseract
                                       (single-line PSM per cell — far more
                                       reliable for Bangla than whole-image OCR)
                                     • remaining page text OCR'd with Tesseract
                                       (ben+eng by default), grouped into
                                       paragraphs using Tesseract's own reading
                                       order, with a bbox-height heuristic for
                                       headings
                                     • table regions are excluded from the text
                                       pass so cell content isn't duplicated

Both paths merge into one per-page block list (headings / paragraphs / tables,
sorted top-to-bottom) → rendered as a single Markdown document.
```

## Install

Needs the Tesseract binary with the Bangla language pack, plus the Python package.

```bash
# Debian/Ubuntu
sudo apt-get install tesseract-ocr tesseract-ocr-ben

# Python package (editable install from this directory)
pip install -e .
# ...or with the optional web UI:
pip install -e ".[web]"
```

Or skip the local Tesseract install entirely and use the Docker image (see below).

## CLI usage

```bash
banglaocr2md input.pdf -o output.md

# Only Bangla, no English fallback
banglaocr2md input.pdf --lang ben -o output.md

# Force every page through OCR (e.g. a PDF with a broken/garbled text layer)
banglaocr2md input.pdf --force-ocr -o output.md

# Higher DPI for small/dense scanned text
banglaocr2md input.pdf --dpi 400 -o output.md

# Mark page boundaries in the output
banglaocr2md input.pdf --page-separators -o output.md
```

Run `banglaocr2md --help` for the full option list.

## Web UI

```bash
pip install -e ".[web]"
uvicorn banglaocr2md.webapp:app --reload
```

Open `http://localhost:8000`, upload a PDF, get Markdown back. There's also a
plain-text endpoint for scripting:

```bash
curl -F "file=@input.pdf" -F "lang=ben+eng" http://localhost:8000/convert.md
```

## Docker

```bash
docker build -t banglaocr2md .
docker run -p 8000:8000 banglaocr2md
```

## Apify Actor

The `.actor/` folder packages the converter as an [Apify](https://apify.com) Actor.
The Actor image installs Tesseract with the Bangla language pack, downloads each
PDF from the input URLs (or an uploaded file), and returns one dataset item per
PDF plus a `pdf-N.md` file in the run's key-value store.

It bills per finished page with two pay-per-event events, which you define in
the Apify Console under Monetization:

| Event | When it fires |
| --- | --- |
| `digital-page` | A page read straight from its text layer |
| `scanned-page` | A page rasterized and OCR'd with Tesseract |

Remove the default `apify-default-dataset-item` event (or price it at zero) so
results aren't billed twice. Run it locally with `pip install -e ".[actor]"` and
`python -m banglaocr2md.actor`, with input in
`storage/key_value_stores/default/INPUT.json`.

## Library usage

```python
from banglaocr2md import convert_pdf_to_markdown
from banglaocr2md.pipeline import ConvertOptions

markdown = convert_pdf_to_markdown("input.pdf", ConvertOptions(lang="ben+eng", dpi=300))
```

## License

MIT, see `LICENSE`. All dependencies are permissively licensed (PDF rendering uses pypdfium2).

## Known limitations (v1)

- **Reading order is single-column.** Blocks are ordered top-to-bottom by
  vertical position; true multi-column layouts (newspapers, some academic
  papers) will interleave columns rather than reading one column fully
  before the next.
- **Borderless tables aren't structurally detected.** Table extraction (both
  paths) relies on ruling lines. A table with no visible borders is still
  OCR'd/extracted as plain text, just not reconstructed as a Markdown table.
- **Heading detection is a heuristic**, not real layout analysis: font size
  (digital path) or OCR bbox height (scanned path) relative to the page
  median. It works well for clearly distinct title/body sizing, less well
  for subtly-styled documents.
- **Merged/spanning table cells** are not modeled — each grid cell is treated
  independently.

These are reasonable places to extend the pipeline (e.g. swapping in a
learned layout model, or an OCR backend like Surya/PaddleOCR with native
reading-order and table-structure output) without changing the overall
architecture — `extractors/`, `tables/`, and `ocr/` are all independently
pluggable.

## Tests

```bash
pip install -e ".[dev]"
pytest
```

The test suite generates its own synthetic Bangla PDFs (one born-digital, one
rendered-to-image-with-no-text-layer to force the OCR path) and exercises the
full pipeline end-to-end, including real Tesseract OCR — nothing is mocked.

The bundled test font (`tests/fixtures/fonts/Lohit-Bengali.ttf`) is the
Lohit Bengali font, OFL-1.1 licensed; see the accompanying license file in
the same directory.
