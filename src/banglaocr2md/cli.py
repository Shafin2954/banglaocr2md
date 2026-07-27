"""Command-line entrypoint: `banglaocr2md input.pdf -o output.md`."""

from __future__ import annotations

import argparse
import sys

from banglaocr2md.pipeline import ConvertOptions, convert_pdf_to_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="banglaocr2md",
        description=(
            "Convert complex Bangla (or mixed-language) PDFs into Markdown, "
            "with proper table extraction. Born-digital pages are read "
            "directly from the text layer; scanned pages are OCR'd."
        ),
    )
    parser.add_argument("input", help="Path to the input PDF file")
    parser.add_argument(
        "-o", "--output", help="Path to write the output Markdown (default: stdout)"
    )
    parser.add_argument(
        "--lang",
        default="ben+eng",
        help="Tesseract language codes for OCR, e.g. 'ben', 'ben+eng' (default: ben+eng)",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="Rasterization DPI used for scanned pages (default: 300)",
    )
    parser.add_argument(
        "--force-ocr",
        action="store_true",
        help="OCR every page even if it already has an extractable text layer",
    )
    parser.add_argument(
        "--page-separators",
        action="store_true",
        help="Insert an HTML page-number comment and a rule between pages",
    )
    parser.add_argument(
        "--min-confidence",
        type=float,
        default=30.0,
        help="Minimum Tesseract word confidence (0-100) to keep during OCR (default: 30)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    options = ConvertOptions(
        lang=args.lang,
        dpi=args.dpi,
        force_ocr=args.force_ocr,
        page_separators=args.page_separators,
        min_confidence=args.min_confidence,
    )

    markdown = convert_pdf_to_markdown(args.input, options)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(markdown)
    else:
        sys.stdout.write(markdown)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
