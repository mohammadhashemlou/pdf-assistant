"""PDF text extraction with Persian/Arabic normalisation.

PyMuPDF gives us blocks with font information. We keep that information because
it is the cheapest way to detect headings, and headings become the `section`
label that every answer cites.
"""

from __future__ import annotations

import hashlib
import re
import statistics
from pathlib import Path

from rag.types import Document, Page, Paragraph

try:  # pragma: no cover - import guard for a clearer error message
    import pymupdf as fitz  # PyMuPDF >= 1.24
except ImportError:  # pragma: no cover
    try:
        import fitz
    except ImportError:
        fitz = None


class PdfError(RuntimeError):
    pass


class ScannedPdfError(PdfError):
    """Raised when a PDF has no usable text layer (it needs OCR)."""


# --------------------------------------------------------------- normalisation
_TRANS = {
    ord("\u064a"): "\u06cc",  # arabic yeh   -> persian yeh
    ord("\u0643"): "\u06a9",  # arabic kaf   -> persian kaf
    ord("\u0629"): "\u0647",  # teh marbuta  -> heh
    ord("\u0640"): "",        # tatweel
    ord("\u00ad"): "",        # soft hyphen
    ord("\ufeff"): "",
    ord("\u00a0"): " ",
    ord("\u2009"): " ",
    ord("\u200a"): " ",
}
for _i in range(10):  # arabic-indic + persian digits -> ascii digits
    _TRANS[0x0660 + _i] = str(_i)
    _TRANS[0x06F0 + _i] = str(_i)

# bidi control characters that make retrieval noisy
_BIDI = {ord(c): "" for c in "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"}


def normalize_text(text: str) -> str:
    text = text.translate(_TRANS).translate(_BIDI)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _join_lines(lines: list[str]) -> str:
    """Join wrapped lines, repairing hyphenated words."""

    out = ""
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if not out:
            out = line
        elif out.endswith("-") and len(out) > 1 and line[:1].islower():
            out = out[:-1] + line
        else:
            out = f"{out} {line}"
    return out.strip()


# ------------------------------------------------------------------ detection
_NUMBERED = re.compile(r"^(\d+(?:\.\d+)*)[.)\-]?\s+\S")
_SENTENCE_END = (".", "!", "?", "\u061f", "\u06d4")


def _looks_like_heading(text: str, size: float, body: float, bold: bool) -> bool:
    if not text or len(text) > 140 or len(text.split()) > 18:
        return False
    if size >= body * 1.12:
        return True
    if bold and size >= body * 0.97 and not text.endswith(_SENTENCE_END):
        return True
    if _NUMBERED.match(text) and len(text) <= 120:
        return True
    if len(text) > 3 and text.isupper() and not text.endswith(_SENTENCE_END):
        return True
    return False


def _page_paragraphs(page, body_hint: float) -> tuple[list[Paragraph], list[float]]:
    data = page.get_text("dict")
    sizes: list[float] = []
    raw: list[tuple[float, float, str, float, bool]] = []

    for block in data.get("blocks", []):
        if block.get("type") != 0:  # 0 == text block
            continue
        lines: list[str] = []
        block_size = 0.0
        bold = False
        for line in block.get("lines", []):
            pieces: list[str] = []
            for span in line.get("spans", []):
                txt = span.get("text", "")
                if not txt.strip():
                    if pieces:
                        pieces.append(" ")
                    continue
                pieces.append(txt)
                size = float(span.get("size", 0.0) or 0.0)
                sizes.append(size)
                block_size = max(block_size, size)
                if int(span.get("flags", 0)) & 2 ** 4:  # bold flag
                    bold = True
            joined = "".join(pieces).strip()
            if joined:
                lines.append(joined)
        text = _join_lines(lines)
        if text:
            raw.append((block.get("bbox", (0, 0, 0, 0))[1], block.get("bbox", (0, 0, 0, 0))[0], text, block_size, bold))

    body = body_hint
    if sizes:
        body = statistics.median(sizes) or body_hint

    raw.sort(key=lambda item: (round(item[0] / 4), item[1]))

    paragraphs: list[Paragraph] = []
    for _, _, text, size, bold in raw:
        text = normalize_text(text)
        if not text:
            continue
        paragraphs.append(Paragraph(text=text, is_heading=_looks_like_heading(text, size, body, bold)))
    return paragraphs, sizes


def file_sha256(path: Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            block = fh.read(chunk)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def extract_pdf(path: str | Path) -> Document:
    if fitz is None:  # pragma: no cover
        raise PdfError("PyMuPDF is not installed. Run: pip install pymupdf")

    path = Path(path)
    if not path.exists():
        raise PdfError(f"File not found: {path}")
    if path.suffix.lower() != ".pdf":
        raise PdfError(f"Not a PDF file: {path.name}")

    try:
        doc = fitz.open(path)
    except Exception as exc:  # pragma: no cover - corrupt file
        raise PdfError(f"Cannot open PDF: {exc}") from exc

    pages: list[Page] = []
    all_sizes: list[float] = []
    try:
        for index, page in enumerate(doc):
            paragraphs, sizes = _page_paragraphs(page, body_hint=10.0)
            all_sizes.extend(sizes)
            pages.append(Page(number=index + 1, paragraphs=paragraphs))
        title = (doc.metadata or {}).get("title") or path.stem
    finally:
        doc.close()

    document = Document(doc_id=file_sha256(path), path=path, title=title.strip(), pages=pages)

    if document.char_count < 80 * max(document.page_count, 1):
        raise ScannedPdfError(
            f"'{path.name}' has almost no extractable text "
            f"({document.char_count} chars over {document.page_count} pages). "
            "It is probably a scanned PDF and needs OCR, which this version does not support."
        )
    return document
