from __future__ import annotations

import pytest

from rag.extract import normalize_text

try:
    import fitz
except ImportError:  # pragma: no cover
    fitz = None


def test_arabic_letters_normalised_to_persian():
    assert normalize_text("\u0643\u062a\u0627\u0628") == "\u06a9\u062a\u0627\u0628"
    assert normalize_text("\u064a\u06a9") == "\u06cc\u06a9"


def test_digits_normalised_to_ascii():
    assert normalize_text("\u0661\u0662\u0663") == "123"
    assert normalize_text("\u06f1\u06f2\u06f3") == "123"


def test_bidi_marks_and_tatweel_removed():
    assert normalize_text("a\u200fb\u0640c") == "abc"


def test_whitespace_collapsed():
    assert normalize_text("hello   \n\n\n  world") == "hello\n\nworld"


@pytest.mark.skipif(fitz is None, reason="PyMuPDF not installed")
def test_extract_pdf_roundtrip(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 100), "Retrieval augmented generation combines search and generation.", fontsize=11)
    page.insert_text((72, 130), "It reduces hallucination because answers are grounded in sources.", fontsize=11)
    doc.save(pdf_path)
    doc.close()

    from rag.extract import extract_pdf

    extracted = extract_pdf(pdf_path)
    assert extracted.page_count == 1
    assert "grounded" in extracted.pages[0].text
    assert len(extracted.doc_id) == 64
