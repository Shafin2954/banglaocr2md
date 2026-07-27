"""Assemble a Document (per-page ordered blocks) into a single Markdown string."""

from __future__ import annotations

from banglaocr2md.models import BlockType, Document, TableBlock, TextBlock
from banglaocr2md.tables.to_markdown import rows_to_markdown


def _page_markdown(page) -> str:
    parts: list[str] = []
    for block in page.blocks:
        if isinstance(block, TextBlock):
            if block.type == BlockType.HEADING:
                level = min(max(block.level, 1), 6)
                parts.append("#" * level + " " + block.text.strip())
            elif block.text.strip():
                parts.append(block.text.strip())
        elif isinstance(block, TableBlock):
            md_table = rows_to_markdown(block.rows, header=block.header)
            if md_table:
                parts.append(md_table)
    return "\n\n".join(parts)


def build_markdown(document: Document, page_separators: bool = False) -> str:
    page_texts = [_page_markdown(page) for page in document.pages]

    if page_separators:
        chunks = [
            f"<!-- page {i + 1} -->\n\n{text}" if text else f"<!-- page {i + 1} -->"
            for i, text in enumerate(page_texts)
        ]
        body = "\n\n---\n\n".join(chunks)
    else:
        body = "\n\n".join(t for t in page_texts if t.strip())

    return body.strip() + "\n"
