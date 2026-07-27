from banglaocr2md.pipeline import convert_pdf_to_markdown


def test_scanned_pdf_is_ocrd_and_has_table(scanned_pdf):
    md = convert_pdf_to_markdown(scanned_pdf)

    # The larger-font title should be promoted to a heading.
    assert any(line.startswith("#") and "শিরোনাম" in line for line in md.splitlines())

    # Real Tesseract OCR on rendered Bangla glyphs -- allow minor misreads,
    # but the table structure and most cell text should come through.
    assert "|" in md, "expected a markdown table to be detected"
    assert md.count("---") >= 1

    table_lines = [line for line in md.splitlines() if line.strip().startswith("|")]
    assert len(table_lines) >= 4, f"expected header + separator + 3 data rows, got: {table_lines}"

    # Header row should contain recognizable Bangla product-table words.
    assert any("পণ্য" in line or "মূল্য" in line for line in table_lines[:1])

    # At least a couple of the known row labels should be OCR'd correctly.
    hits = sum(1 for word in ["চাল", "ডাল", "তেল"] if word in md)
    assert hits >= 2, f"expected most row labels to be recognized, markdown was:\n{md}"
