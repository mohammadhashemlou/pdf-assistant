"""PDF text extraction with Persian/Arabic normalisation.

PyMuPDF gives us blocks with font information. We keep that information because
it is the cheapest way to detect headings, and headings become the `section`
label that every answer cites.
"""

from __future__ import annotations

import hashlib
import re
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
# Persian theses number with Persian digits and chain the parts with hyphens:
# "۲-۱-۳ عنوان". \d matches those digits in Python, but the chain needs its own
# separator class.
_DIGITS = r"[\d\u06f0-\u06f9\u0660-\u0669]"
_NUMBERED = re.compile(rf"^{_DIGITS}+(?:[.\-]{_DIGITS}+)*[.)\-]?\s+\S")
_TERMINAL = (".", "!", "?", "\u061f", "\u06d4", "،", ",", ";")
# Lines that are headings by name, whatever their size.
_HEADING_WORDS = re.compile(
    r"^(?:فصل|بخش|پیوست|ضمیمه|چکیده|مقدمه|نتیجه\s*گیری|نتیجه‌گیری|منابع|مراجع|فهرست|"
    r"سپاسگزاری|تقدیر|سپاس|کلمات\s+کلیدی|واژه\s*های\s+کلیدی|"
    r"abstract|introduction|conclusion|references|bibliography|contents|chapter|section|appendix)\b",
    re.IGNORECASE,
)


def _looks_like_heading(text: str, size: float, body: float, bold_ratio: float) -> bool:
    """Decide whether a block is a heading rather than body text.

    The size test needs a *document-wide* body size: on a page with footnotes or
    a dense reference list the per-page median drops well below the body text,
    and then every paragraph looks "bigger than the body" and is treated as a
    heading. Those blocks were also dropped from the chunks, so a thesis lost
    its introduction that way.
    """

    text = text.strip()
    if not text or len(text) > 100 or len(text.split()) > 14:
        return False
    if text.endswith(_TERMINAL):
        return False
    if _HEADING_WORDS.match(text):
        return True
    if size >= body * 1.15:
        return True
    if bold_ratio >= 0.6 and size >= body * 0.98:
        return True
    if _NUMBERED.match(text) and len(text) <= 80:
        return True
    if len(text) > 3 and text.isupper():
        return True
    return False


def _page_paragraphs(page, body: float) -> tuple[list[Paragraph], list[float]]:
    data = page.get_text("dict")
    sizes: list[float] = []
    raw: list[tuple[float, float, str, float, float]] = []

    for block in data.get("blocks", []):
        if block.get("type") != 0:  # 0 == text block
            continue
        lines: list[str] = []
        block_size = 0.0
        chars = bold_chars = 0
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
                chars += len(txt.strip())
                if int(span.get("flags", 0)) & 2 ** 4:  # bold flag
                    bold_chars += len(txt.strip())
            joined = "".join(pieces).strip()
            if joined:
                lines.append(joined)
        text = _join_lines(lines)
        if text:
            # A block with one bold word in it is body text, not a heading; the
            # share of bold characters is what separates the two.
            ratio = bold_chars / chars if chars else 0.0
            bbox = block.get("bbox", (0, 0, 0, 0))
            raw.append((bbox[1], bbox[0], text, block_size, ratio))

    if not sizes:
        return [], []

    raw.sort(key=lambda item: (round(item[0] / 4), item[1]))

    paragraphs: list[Paragraph] = []
    for _, _, text, size, ratio in raw:
        text = normalize_text(text)
        if not text:
            continue
        paragraphs.append(Paragraph(text=text, is_heading=_looks_like_heading(text, size, body, ratio)))
    return paragraphs, sizes


def _body_size(doc) -> float:
    """The size that carries most of the characters in the document.

    Median of the span sizes is the obvious guess and the wrong one: a page of
    footnotes has more small spans than body spans, so the median lands on the
    footnote size and the body text starts to look like a heading.
    """

    weights: dict[float, int] = {}
    for page in doc:
        for block in page.get_text("dict").get("blocks", []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    text = span.get("text", "").strip()
                    if not text:
                        continue
                    size = round(float(span.get("size", 0.0) or 0.0), 1)
                    if 4.0 <= size <= 40.0:
                        weights[size] = weights.get(size, 0) + len(text)
    if not weights:
        return 10.0
    return max(weights.items(), key=lambda item: item[1])[0]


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
        body = _body_size(doc)
        for index, page in enumerate(doc):
            paragraphs, sizes = _page_paragraphs(page, body)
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
