"""Core data types shared across the RAG pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class Paragraph:
    """A visual block of text inside a PDF page."""

    text: str
    is_heading: bool = False


@dataclass(slots=True)
class Page:
    number: int
    paragraphs: list[Paragraph]

    @property
    def text(self) -> str:
        return "\n".join(p.text for p in self.paragraphs)

    @property
    def char_count(self) -> int:
        return sum(len(p.text) for p in self.paragraphs)


@dataclass(slots=True)
class Document:
    doc_id: str
    path: Path
    title: str
    pages: list[Page]

    @property
    def page_count(self) -> int:
        return len(self.pages)

    @property
    def char_count(self) -> int:
        return sum(p.char_count for p in self.pages)


@dataclass(slots=True)
class Chunk:
    id: str
    doc_id: str
    page: int
    section: str
    text: str
    index: int = 0

    def metadata(self) -> dict[str, str | int]:
        return {
            "doc_id": self.doc_id,
            "page": self.page,
            "section": self.section,
            "index": self.index,
            "chars": len(self.text),
        }


@dataclass(slots=True)
class Retrieved:
    chunk_id: str
    text: str
    page: int
    section: str
    score: float


@dataclass(slots=True)
class Source:
    """What we show under an answer so the user can verify it."""

    n: int
    page: int
    section: str
    score: float
    preview: str
