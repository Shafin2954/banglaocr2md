"""Render extracted table rows as a GitHub-Flavored-Markdown table."""

from __future__ import annotations


def _clean_cell(value: str | None) -> str:
    text = (value or "").strip()
    text = text.replace("\r\n", " ").replace("\n", "<br>")
    text = text.replace("|", "\\|")
    return text


def rows_to_markdown(rows: list[list[str | None]], header: bool = True) -> str:
    """Convert a rectangular-ish grid of cell strings into a GFM markdown table.

    Rows are padded to equal length. When `header` is False an empty header
    row is synthesized, since GFM tables always require one.
    """
    rows = [list(r) for r in rows if r is not None]
    if not rows:
        return ""

    n_cols = max(len(r) for r in rows)
    padded = [[_clean_cell(c) for c in r] + [""] * (n_cols - len(r)) for r in rows]

    if header:
        header_row, data_rows = padded[0], padded[1:]
    else:
        header_row, data_rows = [""] * n_cols, padded

    lines = [
        "| " + " | ".join(header_row) + " |",
        "| " + " | ".join(["---"] * n_cols) + " |",
    ]
    lines.extend("| " + " | ".join(row) + " |" for row in data_rows)
    return "\n".join(lines)
