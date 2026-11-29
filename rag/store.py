"""Persistent vector store backed by ChromaDB."""

from __future__ import annotations

from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from rag.types import Chunk, Retrieved

ADD_BATCH = 256


class ChunkStore:
    def __init__(self, path: str | Path, collection_name: str = "pdf_chunks") -> None:
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=str(self.path),
            settings=ChromaSettings(anonymized_telemetry=False, allow_reset=True),
        )
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    # ------------------------------------------------------------------ write
    def add(self, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have the same length")
        for start in range(0, len(chunks), ADD_BATCH):
            batch = chunks[start:start + ADD_BATCH]
            self._collection.add(
                ids=[c.id for c in batch],
                embeddings=embeddings[start:start + ADD_BATCH],
                documents=[c.text for c in batch],
                metadatas=[c.metadata() for c in batch],
            )

    def delete_doc(self, doc_id: str) -> None:
        self._collection.delete(where={"doc_id": doc_id})

    def reset(self) -> None:
        name = self._collection.name
        self._client.delete_collection(name)
        self._collection = self._client.get_or_create_collection(
            name=name, metadata={"hnsw:space": "cosine"}
        )

    # ------------------------------------------------------------------- read
    def has_doc(self, doc_id: str) -> bool:
        result = self._collection.get(where={"doc_id": doc_id}, limit=1, include=["metadatas"])
        return bool(result.get("ids"))

    def count(self) -> int:
        return self._collection.count()

    def doc_chunks(self, doc_id: str) -> list[Retrieved]:
        """Every chunk of one document, in reading order.

        Used by the overview path, which needs coverage of the whole document
        rather than the handful of passages closest to a query vector.
        """

        result = self._collection.get(
            where={"doc_id": doc_id}, include=["documents", "metadatas"]
        )
        rows: list[Retrieved] = []
        for chunk_id, text, meta in zip(
            result.get("ids") or [],
            result.get("documents") or [],
            result.get("metadatas") or [],
        ):
            meta = meta or {}
            rows.append(
                Retrieved(
                    chunk_id=chunk_id,
                    text=text or "",
                    page=int(meta.get("page", 0)),
                    section=str(meta.get("section", "")),
                    score=1.0,
                )
            )
        rows.sort(key=lambda r: (r.page, r.chunk_id))
        return rows

    def query(
        self,
        vector: list[float],
        doc_id: str | None = None,
        k: int = 6,
    ) -> list[Retrieved]:
        if self.count() == 0:
            return []

        kwargs: dict = {
            "query_embeddings": [vector],
            "n_results": max(1, k),
            "include": ["documents", "metadatas", "distances"],
        }
        if doc_id:
            kwargs["where"] = {"doc_id": doc_id}

        result = self._collection.query(**kwargs)
        documents = (result.get("documents") or [[]])[0]
        metadatas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        ids = (result.get("ids") or [[]])[0]

        hits: list[Retrieved] = []
        for chunk_id, text, meta, distance in zip(ids, documents, metadatas, distances):
            hits.append(
                Retrieved(
                    chunk_id=chunk_id,
                    text=text or "",
                    page=int((meta or {}).get("page", 0)),
                    section=str((meta or {}).get("section", "")),
                    score=round(1.0 - float(distance), 4),
                )
            )
        return hits
