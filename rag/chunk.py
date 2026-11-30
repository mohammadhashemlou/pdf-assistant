"""Split a document into overlapping, citation-friendly chunks.

Rules that matter for answer quality:
  * never split mid-sentence unless a sentence is longer than the budget;
  * carry a small overlap so a fact on a boundary is not lost;
  * every chunk keeps its page number and the heading it falls under.
"""

from __future__ import annotations

import re

from rag.types import Chunk, Document

_SENT_SPLIT = re.compile(r"(?<=[.!?\u061f])\s+")


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENT_SPLIT.split(text) if s.strip()]


def _hard_split(text: str, size: int) -> list[str]:
    out: list[str] = []
    buf: list[str] = []
    length = 0
    for word in text.split(" "):
        if buf and length + len(word) + 1 > size:
            out.append(" ".join(buf))
            buf, length = [word], len(word)
        else:
            buf.append(word)
            length += len(word) + 1
    if buf:
        out.append(" ".join(buf))
    return out


def _pieces(text: str, size: int) -> list[str]:
    """Break a paragraph into pieces that each fit in `size` characters."""

    if len(text) <= size:
        return [text]

    pieces: list[str] = []
    buf = ""
    for sentence in _sentences(text):
        if len(sentence) > size:
            if buf:
                pieces.append(buf)
                buf = ""
            pieces.extend(_hard_split(sentence, size))
            continue
        if buf and len(buf) + len(sentence) + 1 > size:
            pieces.append(buf)
            buf = sentence
        else:
            buf = f"{buf} {sentence}".strip()
    if buf:
        pieces.append(buf)
    return pieces


def _overlap_tail(text: str, overlap: int) -> str:
    """Return the last `overlap` characters, snapped to a sentence boundary."""

    if overlap <= 0 or len(text) <= overlap:
        return ""
    tail = text[-overlap:]
    match = re.search(r"[.!?\u061f]\s", tail)
    if match and match.end() < len(tail) - 30:
        return tail[match.end():].strip()
    space = tail.find(" ")
    if 0 <= space <= 40:
        return tail[space + 1:].strip()
    return tail.strip()


def _merge_small(chunks: list[Chunk], min_chars: int, size: int) -> list[Chunk]:
    if not chunks:
        return []
    merged: list[Chunk] = [chunks[0]]
    for chunk in chunks[1:]:
        prev = merged[-1]
        if (
            len(chunk.text) < min_chars
            and prev.page == chunk.page
            and len(prev.text) + len(chunk.text) <= int(size * 1.25)
        ):
            merged[-1] = Chunk(
                id=prev.id,
                doc_id=prev.doc_id,
                page=prev.page,
                section=prev.section,
                text=f"{prev.text} {chunk.text}".strip(),
                index=prev.index,
            )
        else:
            merged.append(chunk)
    return [c for c in merged if c.text.strip()]


def chunk_document(
    document: Document,
    size: int = 2400,
    overlap: int = 320,
    min_chars: int = 180,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    counter = 0
    section = document.title

    for page in document.pages:
        buffer: list[str] = []
        buffer_len = 0

        def flush() -> None:
            nonlocal buffer, buffer_len, counter
            text = " ".join(buffer).strip()
            if not text:
                buffer, buffer_len = [], 0
                return
            chunks.append(
                Chunk(
                    id=f"{document.doc_id[:10]}-p{page.number}-{counter:04d}",
                    doc_id=document.doc_id,
                    page=page.number,
                    section=section,
                    text=text,
                    index=counter,
                )
            )
            counter += 1
            tail = _overlap_tail(text, overlap)
            buffer = [tail] if tail else []
            buffer_len = len(tail)

        for paragraph in page.paragraphs:
            if paragraph.is_heading:
                if buffer_len:
                    flush()
                section = paragraph.text[:120]
                # The heading opens the section *and* stays in the text: it is
                # the word a reader searches for ("نتیجه‌گیری"), so dropping it
                # from the chunk makes exactly those questions unfindable.
                buffer = [section]
                buffer_len = len(section)
                continue

            for piece in _pieces(paragraph.text, size):
                if buffer_len and buffer_len + len(piece) + 1 > size:
                    flush()
                buffer.append(piece)
                buffer_len += len(piece) + 1

        if buffer_len:
            flush()

    return _merge_small(chunks, min_chars, size)


def chunk_stats(chunks: list[Chunk]) -> dict[str, float]:
    if not chunks:
        return {"count": 0, "avg_chars": 0, "min_chars": 0, "max_chars": 0, "pages": 0}
    sizes = [len(c.text) for c in chunks]
    return {
        "count": len(chunks),
        "avg_chars": round(sum(sizes) / len(sizes)),
        "min_chars": min(sizes),
        "max_chars": max(sizes),
        "pages": len({c.page for c in chunks}),
    }
