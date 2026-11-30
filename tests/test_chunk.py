from __future__ import annotations

from pathlib import Path

from rag.chunk import chunk_document, chunk_stats
from rag.types import Document, Page, Paragraph


def make_doc(pages: list[list[Paragraph]], title: str = "Test Document") -> Document:
    return Document(
        doc_id="a" * 64,
        path=Path("test.pdf"),
        title=title,
        pages=[Page(number=i + 1, paragraphs=p) for i, p in enumerate(pages)],
    )


def test_single_paragraph_fits_in_one_chunk():
    doc = make_doc([[Paragraph("This is a short paragraph about retrieval.")]])
    chunks = chunk_document(doc, size=500, overlap=50, min_chars=10)
    assert len(chunks) == 1
    assert chunks[0].page == 1
    assert chunks[0].text.startswith("This is a short paragraph")


def test_chunks_never_exceed_budget_by_much():
    long_text = " ".join(f"Sentence number {i} explains something useful." for i in range(80))
    doc = make_doc([[Paragraph(long_text)]])
    size, overlap = 300, 60
    chunks = chunk_document(doc, size=size, overlap=overlap, min_chars=10)

    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk.text) <= size + overlap + 40


def test_page_numbers_are_preserved():
    pages = [[Paragraph("Alpha content on the first page. " * 6)] for _ in range(3)]
    doc = make_doc(pages)
    chunks = chunk_document(doc, size=200, overlap=40, min_chars=10)
    assert {c.page for c in chunks} == {1, 2, 3}


def test_headings_become_section_labels():
    doc = make_doc(
        [
            [
                Paragraph("2. Methodology", is_heading=True),
                Paragraph("We used NSGA-II with a memetic local search. " * 8),
            ]
        ]
    )
    chunks = chunk_document(doc, size=400, overlap=40, min_chars=10)
    assert chunks[0].section == "2. Methodology"
    assert "NSGA-II" in chunks[0].text


def test_heading_stays_in_the_chunk_text():
    # "what does the conclusion say?" is a search for the word the heading
    # carries, so the heading has to be part of the searchable text too.
    doc = make_doc(
        [
            [
                Paragraph("Conclusion", is_heading=True),
                Paragraph("The proposed algorithm wins in most scenarios. " * 8),
            ]
        ]
    )
    chunks = chunk_document(doc, size=400, overlap=40, min_chars=10)
    assert chunks[0].text.startswith("Conclusion")
    assert chunks[0].section == "Conclusion"


def test_overlap_carries_context_between_chunks():
    text = " ".join(f"Fact {i} is stated clearly here." for i in range(40))
    doc = make_doc([[Paragraph(text)]])
    chunks = chunk_document(doc, size=260, overlap=120, min_chars=10)
    assert len(chunks) >= 2
    first_tail = chunks[0].text[-60:]
    assert first_tail.split(".")[0][:20] in chunks[1].text


def test_ids_are_unique_and_stats_are_sane():
    text = " ".join(f"Word {i} appears in this document." for i in range(60))
    doc = make_doc([[Paragraph(text)], [Paragraph(text)]])
    chunks = chunk_document(doc, size=250, overlap=50, min_chars=10)
    ids = [c.id for c in chunks]
    assert len(ids) == len(set(ids))

    stats = chunk_stats(chunks)
    assert stats["count"] == len(chunks)
    assert stats["min_chars"] <= stats["avg_chars"] <= stats["max_chars"]


def test_empty_document_returns_no_chunks():
    doc = make_doc([[]])
    assert chunk_document(doc) == []
