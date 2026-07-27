"""Shared data model for extracted document content."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class BlockType(str, Enum):
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    TABLE = "table"


@dataclass
class TextBlock:
    text: str
    y: float
    type: BlockType = BlockType.PARAGRAPH
    level: int = 1  # heading level 1-6, ignored for paragraphs


@dataclass
class TableBlock:
    rows: list[list[str]]
    y: float
    header: bool = True
    type: BlockType = BlockType.TABLE


Block = TextBlock | TableBlock


@dataclass
class Page:
    index: int
    blocks: list[Block] = field(default_factory=list)
    is_digital: bool = True


@dataclass
class Document:
    pages: list[Page] = field(default_factory=list)
    source: str = ""
