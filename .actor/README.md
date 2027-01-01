# Bangla PDF to Markdown (OCR + tables)

Turn Bangla and mixed Bangla/English PDFs into clean Markdown: headings,
paragraphs and tables, ready for search, RAG pipelines, LLMs or editing.

It handles both kinds of PDF in one run, page by page:

- **Digital pages** (exported from Word, Google Docs, websites) are read straight
  from the text layer. Fast and exact.
- **Scanned pages** (phone scans, office scanners, photocopies) are read with
  Bangla + English OCR (Tesseract), and ruled tables come out as Markdown tables.

Scanner apps often add a hidden, English-only text layer to scans, which turns
Bangla into gibberish in most converters. This Actor spots those layers and
reads the page image instead.

## How to use it

1. Paste one or more PDF links, or upload a PDF.
2. Pick the OCR language (Bangla + English by default).
3. Start the run. Each PDF gives one dataset item and one `pdf-N.md` file in
   the run's key-value store.

## Input

| Field | What it does |
| --- | --- |
| PDF URLs | Direct links to PDF files. |
| Or upload a PDF | A single file instead of links. |
| OCR language | Bangla + English, Bangla only, or English only. |
| OCR every page | Ignore text layers and OCR everything. Use it for old Bijoy/ANSI PDFs whose text copies out garbled. |
| Scan resolution (DPI) | 300 by default. Raise it for small print. |
| Max pages per PDF | Stop early on long files. |
| Mark page boundaries | Add a page marker between pages. |
| Minimum OCR confidence | Drop OCR words below this confidence. |

## Output

Each dataset item has the source `url`, the `markdown`, the key of the saved
`.md` file, and page counts (`pages`, `digitalPages`, `scannedPages`). A PDF
that fails (not a PDF, broken link) gets an item with an `error` instead, and
the run carries on with the next one.

## Pricing

You pay per finished page, so a run that stops early never bills for
unfinished work:

| Page type | Price |
| --- | --- |
| Scanned page (OCR) | $0.01 |
| Digital page (text layer) | $0.001 |

Set a maximum cost per run and the Actor stops cleanly when it is reached.

## Speed and limits

- A few seconds per scanned page on the default 4 GB memory.
- Files up to 200 MB.
- Tables need visible ruling lines. Tables without lines come out as text.
- Strongly skewed or low-quality scans give weaker OCR. Scan at 300 DPI or more
  where you can.
- Handwriting is not supported.

## Privacy

Files are processed inside your own Apify run and saved only to that run's
storage. Nothing is sent to any other service.
