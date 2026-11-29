"""Embedding via the local Ollama server (bge-m3 by default).

Using Ollama for embeddings keeps the whole stack on one runtime: no PyTorch,
no CUDA wheels, one place to manage models.
"""

from __future__ import annotations

from rag.ollama import OllamaClient, OllamaError

BATCH_SIZE = 16


class Embedder:
    def __init__(self, client: OllamaClient, model: str = "bge-m3") -> None:
        self.client = client
        self.model = model
        self._dim: int | None = None

    @property
    def dim(self) -> int | None:
        return self._dim

    def embed_one(self, text: str) -> list[float]:
        return self.embed([text])[0]

    def embed(self, texts: list[str], progress=None) -> list[list[float]]:
        if not texts:
            return []

        vectors: list[list[float]] = []
        total = len(texts)
        for start in range(0, total, BATCH_SIZE):
            batch = [t if t.strip() else " " for t in texts[start:start + BATCH_SIZE]]
            try:
                result = self.client.embed(self.model, batch)
            except OllamaError:
                raise
            vectors.extend(result)
            if progress is not None:
                progress(min(start + len(batch), total), total)

        if vectors:
            self._dim = len(vectors[0])
        if len(vectors) != total:
            raise OllamaError(
                f"Expected {total} embeddings from '{self.model}', got {len(vectors)}."
            )
        return vectors
