"""Retrieval and context assembly."""

from __future__ import annotations

from rag.config import Settings
from rag.embed import Embedder
from rag.store import ChunkStore
from rag.types import Retrieved, Source


class Retriever:
    def __init__(self, store: ChunkStore, embedder: Embedder, settings: Settings) -> None:
        self.store = store
        self.embedder = embedder
        self.settings = settings

    def search(self, question: str, doc_id: str | None = None, k: int | None = None) -> list[Retrieved]:
        question = question.strip()
        if not question:
            return []
        vector = self.embedder.embed_one(question)
        hits = self.store.query(vector, doc_id=doc_id, k=k or self.settings.top_k)
        return [hit for hit in hits if hit.score >= self.settings.min_score]

    def overview(self, doc_id: str, limit: int = 8) -> list[Retrieved]:
        """Sample the document for questions that similarity search cannot answer.

        "What is this about?" has no neighbourhood in vector space, so we take the
        opening of the document plus evenly spaced passages across it. The result
        is coverage, not relevance — every sampled passage keeps its real page
        number so the answer can still be checked.
        """

        rows = self.store.doc_chunks(doc_id)
        if not rows:
            return []
        if len(rows) <= limit:
            return rows

        indices = {0, 1}
        for step in range(1, limit - 1):
            indices.add(round(step * (len(rows) - 1) / (limit - 1)))
        return [rows[i] for i in sorted(indices)][:limit]

    @staticmethod
    def build_context(hits: list[Retrieved], persian: bool = True) -> tuple[str, list[Source]]:
        """Turn retrieved chunks into a numbered, page-labelled context block."""

        ordered = sorted(hits, key=lambda h: (h.page, -h.score))
        seen: set[str] = set()
        blocks: list[str] = []
        sources: list[Source] = []

        for hit in ordered:
            fingerprint = hit.text[:120]
            if fingerprint in seen:
                continue
            seen.add(fingerprint)

            n = len(sources) + 1
            if persian:
                label = f"[منبع {n} | صفحه {hit.page}"
            else:
                label = f"[Source {n} | page {hit.page}"
            if hit.section:
                label += f" | {hit.section}"
            label += "]"
            blocks.append(f"{label}\n{hit.text}")

            sources.append(
                Source(
                    n=n,
                    page=hit.page,
                    section=hit.section,
                    score=hit.score,
                    preview=hit.text[:260].replace("\n", " "),
                )
            )

        return "\n\n".join(blocks), sources
