"""FastAPI surface for the RAG core.

Run:
    uvicorn api.main:app --reload --port 8000

Design notes
------------
* One `PdfAssistant` is built once and reused. It owns the Chroma client and the
  Ollama session; rebuilding it per request would reopen the store every time.
* Indexing and answering stream back as Server-Sent Events. A 100-page thesis
  takes tens of seconds to embed, and an answer arrives token by token — a
  single JSON response would leave the UI frozen for both.
* The generators are synchronous on purpose. FastAPI runs sync iterators in a
  worker thread, so a long embedding loop does not block the event loop, and the
  pipeline code stays the plain Python it already is.
"""

from __future__ import annotations

import json
import queue
import shutil
import threading
from dataclasses import asdict
from pathlib import Path
from typing import Iterator

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from rag.config import load_settings
from rag.extract import PdfError
from rag.ollama import OllamaError
from rag.pipeline import PdfAssistant

app = FastAPI(title="PDF Assistant API", version="1.0.0")

# The Next dev server runs on 3000. In production the same origin serves both,
# but during development they are two ports.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

_assistant: PdfAssistant | None = None


def assistant() -> PdfAssistant:
    global _assistant
    if _assistant is None:
        _assistant = PdfAssistant(load_settings())
    return _assistant


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _stream(events: Iterator[dict]) -> Iterator[str]:
    """Wrap a pipeline generator, turning exceptions into a final event.

    A stack trace in the middle of an event stream is invisible to fetch(), so
    every failure becomes `{"type": "error", "message": ...}` and the client can
    show it in the conversation instead of hanging.
    """

    try:
        for event in events:
            yield _sse(event)
    except OllamaError as exc:
        yield _sse({"type": "error", "message": str(exc), "kind": "ollama"})
    except PdfError as exc:
        yield _sse({"type": "error", "message": str(exc), "kind": "pdf"})
    except Exception as exc:  # pragma: no cover - last resort
        yield _sse({"type": "error", "message": f"{type(exc).__name__}: {exc}", "kind": "unknown"})


# --------------------------------------------------------------------- models
class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    doc_id: str | None = None
    history: list[dict[str, str]] = Field(default_factory=list)
    k: int = Field(default=6, ge=1, le=20)
    model: str | None = None
    rewrite: bool | None = None


class DocumentOut(BaseModel):
    doc_id: str
    title: str
    filename: str
    pages: int
    chunks: int
    chars: int
    llm_model: str
    embed_model: str
    indexed_at: str


# --------------------------------------------------------------------- routes
@app.get("/api/health")
def health() -> dict:
    """Server state: is Ollama reachable, which models exist, how much is indexed."""

    return assistant().health()


@app.get("/api/documents", response_model=list[DocumentOut])
def documents() -> list[dict]:
    return [asdict(record) for record in assistant().registry.all()]


@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id: str) -> dict:
    """Drop a document from both the vector store and the registry."""

    worker = assistant()
    if worker.registry.get(doc_id) is None:
        raise HTTPException(status_code=404, detail="document not found")
    worker.store.delete_doc(doc_id)
    worker.registry.remove(doc_id)
    return {"deleted": doc_id}


@app.post("/api/documents")
def index_document(
    file: UploadFile = File(...),
    force: bool = Form(False),
) -> StreamingResponse:
    """Upload a PDF and stream indexing progress.

    Events: `progress` (stage/done/total), then `done` with the report, or
    `error`. The file is written to the same folder the CLI uses, so a document
    indexed from the UI is visible to `cli/ask.py` too.
    """

    filename = Path(file.filename or "document.pdf").name
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="only PDF files are accepted")

    settings = assistant().settings
    target = settings.pdf_dir / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("wb") as handle:
        shutil.copyfileobj(file.file, handle)

    worker = assistant()

    def events() -> Iterator[dict]:
        # The pipeline reports progress through a callback, and a callback cannot
        # yield. So the work runs in a thread and the callback pushes events into
        # a queue that this generator drains — that is what makes the bar move
        # during a long embed instead of after it.
        q: queue.Queue[dict | None] = queue.Queue()

        def progress(stage: str, done: int, total: int) -> None:
            q.put({"type": "progress", "stage": stage, "done": done, "total": total})

        outcome: dict = {}

        def work() -> None:
            try:
                outcome["report"] = worker.index_pdf(target, force=force, progress=progress)
            except Exception as exc:  # re-raised in the request thread below
                outcome["error"] = exc
            finally:
                q.put(None)

        threading.Thread(target=work, daemon=True).start()

        while True:
            item = q.get()
            if item is None:
                break
            yield item

        if "error" in outcome:
            raise outcome["error"]
        yield {"type": "done", "report": asdict(outcome["report"])}

    return StreamingResponse(
        _stream(events()),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/ask")
def ask(request: AskRequest) -> StreamingResponse:
    """Answer a question about a document, streaming sources then tokens."""

    worker = assistant()

    def events() -> Iterator[dict]:
        for event in worker.ask(
            request.question,
            doc_id=request.doc_id,
            history=request.history,
            k=request.k,
            model=request.model,
            rewrite=request.rewrite,
        ):
            if event.get("type") == "sources":
                event = {**event, "sources": [asdict(source) for source in event["sources"]]}
            yield event

    return StreamingResponse(
        _stream(events()),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
