"""Small JSON registry describing which documents are indexed.

ChromaDB stores vectors; this file stores the human-facing facts (title, page
count, which models produced the index) so the UI can list documents without
touching the vector store.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path


@dataclass(slots=True)
class DocRecord:
    doc_id: str
    title: str
    filename: str
    pages: int
    chunks: int
    chars: int
    llm_model: str = ""
    embed_model: str = ""
    indexed_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )


class Registry:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._records: dict[str, DocRecord] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return
        for doc_id, payload in raw.items():
            try:
                self._records[doc_id] = DocRecord(**payload)
            except TypeError:
                continue

    def _save(self) -> None:
        payload = {doc_id: asdict(record) for doc_id, record in self._records.items()}
        self.path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def get(self, doc_id: str) -> DocRecord | None:
        return self._records.get(doc_id)

    def by_filename(self, filename: str) -> DocRecord | None:
        for record in self._records.values():
            if record.filename == filename:
                return record
        return None

    def all(self) -> list[DocRecord]:
        return sorted(self._records.values(), key=lambda r: r.indexed_at, reverse=True)

    def upsert(self, record: DocRecord) -> None:
        self._records[record.doc_id] = record
        self._save()

    def remove(self, doc_id: str) -> None:
        if self._records.pop(doc_id, None) is not None:
            self._save()
