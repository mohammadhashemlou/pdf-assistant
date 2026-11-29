"""High-level orchestration: index a PDF, then answer questions about it."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterator

from rag.chunk import chunk_document, chunk_stats
from rag.config import Settings, load_settings
from rag.embed import Embedder
from rag.extract import extract_pdf
from rag.llm import Answerer
from rag.ollama import OllamaClient, OllamaError
from rag.prompt import looks_like_refusal
from rag.registry import DocRecord, Registry
from rag.retrieve import Retriever
from rag.store import ChunkStore
from rag.types import Source

ProgressFn = Callable[[str, int, int], None]


@dataclass(slots=True)
class IndexReport:
    doc_id: str
    title: str
    pages: int
    chunks: int
    chars: int
    seconds: float
    skipped: bool = False
    stats: dict = field(default_factory=dict)


class PdfAssistant:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or load_settings()
        self.settings.ensure_dirs()

        self.client = OllamaClient(self.settings.ollama_host)
        self.embedder = Embedder(self.client, self.settings.embed_model)
        self.store = ChunkStore(self.settings.chroma_dir, self.settings.collection_name)
        self.registry = Registry(self.settings.index_dir / "registry.json")
        self.retriever = Retriever(self.store, self.embedder, self.settings)
        self.answerer = Answerer(self.client, self.settings)

    # ------------------------------------------------------------------ index
    def index_pdf(
        self,
        path: str | Path,
        force: bool = False,
        progress: ProgressFn | None = None,
    ) -> IndexReport:
        started = time.perf_counter()
        path = Path(path)

        if progress:
            progress("extract", 0, 1)
        document = extract_pdf(path)

        existing = self.registry.get(document.doc_id)
        if existing and self.store.has_doc(document.doc_id) and not force:
            return IndexReport(
                doc_id=document.doc_id,
                title=document.title,
                pages=document.page_count,
                chunks=existing.chunks,
                chars=existing.chars,
                seconds=round(time.perf_counter() - started, 2),
                skipped=True,
                stats={"count": existing.chunks},
            )

        chunks = chunk_document(
            document,
            size=self.settings.chunk_size,
            overlap=self.settings.chunk_overlap,
            min_chars=self.settings.min_chunk_chars,
        )
        if not chunks:
            raise ValueError(f"No text chunks could be built from '{path.name}'.")

        if progress:
            progress("embed", 0, len(chunks))

        vectors = self.embedder.embed(
            [c.text for c in chunks],
            progress=(lambda done, total: progress("embed", done, total)) if progress else None,
        )

        if progress:
            progress("store", 0, 1)
        self.store.delete_doc(document.doc_id)
        self.store.add(chunks, vectors)

        self.registry.upsert(
            DocRecord(
                doc_id=document.doc_id,
                title=document.title,
                filename=path.name,
                pages=document.page_count,
                chunks=len(chunks),
                chars=document.char_count,
                llm_model=self.settings.llm_model,
                embed_model=self.settings.embed_model,
            )
        )

        return IndexReport(
            doc_id=document.doc_id,
            title=document.title,
            pages=document.page_count,
            chunks=len(chunks),
            chars=document.char_count,
            seconds=round(time.perf_counter() - started, 2),
            stats=chunk_stats(chunks),
        )

    # -------------------------------------------------------------------- ask
    def ask(
        self,
        question: str,
        doc_id: str | None = None,
        history: list[dict[str, str]] | None = None,
        k: int | None = None,
    ) -> Iterator[dict]:
        """Yield events: {"type": "sources"|"token"|"done", ...}."""

        search_query = question
        if self.settings.rewrite_followups and history:
            search_query = self.answerer.rewrite_question(question, history)

        hits = self.retriever.search(search_query, doc_id=doc_id, k=k)
        context, sources = self.retriever.build_context(hits)

        yield {"type": "sources", "sources": sources, "query": search_query}

        if not sources:
            message = "در متن پیدا نشد. برای این سؤال بخش مرتبطی در سند پیدا نشد."
            yield {"type": "token", "text": message}
            yield {"type": "done", "answer": message, "refused": True}
            return

        pieces: list[str] = []
        for token in self.answerer.stream(question, context, history):
            pieces.append(token)
            yield {"type": "token", "text": token}

        answer = "".join(pieces).strip()
        yield {"type": "done", "answer": answer, "refused": looks_like_refusal(answer)}

    # ----------------------------------------------------------------- health
    def health(self) -> dict[str, object]:
        report: dict[str, object] = {
            "ollama_host": self.settings.ollama_host,
            "llm_model": self.settings.llm_model,
            "embed_model": self.settings.embed_model,
            "ollama_up": False,
            "models": [],
            "missing": [],
            "chunks": 0,
            "documents": 0,
        }
        if not self.client.is_up():
            report["missing"] = [self.settings.llm_model, self.settings.embed_model]
            return report

        report["ollama_up"] = True
        try:
            models = self.client.list_models()
        except OllamaError:
            models = []
        report["models"] = models

        bases = {m.split(":")[0] for m in models}
        missing = [
            name
            for name in (self.settings.llm_model, self.settings.embed_model)
            if name not in models and name.split(":")[0] not in bases
        ]
        report["missing"] = missing
        report["chunks"] = self.store.count()
        report["documents"] = len(self.registry.all())
        return report


def collect_sources(events: list[dict]) -> list[Source]:
    for event in events:
        if event.get("type") == "sources":
            return event.get("sources", [])
    return []
