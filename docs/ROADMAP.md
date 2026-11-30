# Roadmap

Each phase ends with something you can run and verify. No phase depends on unfinished work from a later one.

## Phase 1 — Environment and model ✅
- [x] Project skeleton, configuration, tests
- [x] Ollama installed, server running with models inside `./models`
- [x] `qwen3:4b-instruct-2507-q4_K_M` and `bge-m3` pulled
- [x] `python cli/doctor.py` reports **ready**
- [x] End-to-end run on a real paper (index 5.7 s, answer ~3 s)

**Done when:** the doctor script prints `ready`.

## Phase 2 — Extraction and chunking ✅
- [x] PyMuPDF extraction with block/font information
- [x] Persian/Arabic normalisation
- [x] Heading detection → `section` metadata
- [x] Overlapping chunker that never splits mid-sentence
- [x] Unit tests

**Done when:** `python cli/index_pdf.py <file>` reports a sane chunk count for a real PDF.

## Phase 3 — Embeddings and vector store ✅
- [x] Batched embeddings through Ollama
- [x] ChromaDB persistence with cosine space
- [x] Document registry (`data/index/registry.json`)
- [x] Hash-based caching, `--force` to rebuild

**Done when:** re-indexing the same file is instant and reports "already indexed".

## Phase 4 — Grounded answers with citations ✅
- [x] Retrieval with score threshold
- [x] Numbered context with page labels
- [x] Strict grounding prompt + refusal path
- [x] Streaming answers
- [x] Follow-up question rewriting

**Done when:** three hand-written questions get correct answers with correct page numbers.

## Phase 5 — First UI ✅ (later removed)
- [x] Upload, index with progress bar, document switcher
- [x] Streaming chat, sources panel, conversation memory
- [x] Health checks and actionable error messages

**Done when:** a non-technical user can index and query a PDF without touching the terminal.

> This was a Streamlit app. It worked, but every control needed a CSS override aimed at Streamlit's
> generated DOM, so it was replaced in Phase 6 and deleted. The lesson stuck: keep the Python side
> headless and put the UI somewhere it can be edited directly.

## Phase 6 — FastAPI service and React frontend ✅
- [x] `api/` — `/api/health`, `/api/documents` (list, upload, delete), `/api/ask` (SSE)
- [x] Indexing progress streamed as `progress` events (thread + queue, since a callback cannot yield)
- [x] `web/` — Next.js 15 / React 19 / TypeScript, App Router
- [x] Persian RTL and English LTR, light and dark, with no flash on first paint
- [x] Model dropdowns, top-k slider, upload with drag-and-drop, per-document delete
- [x] Collapsible sidebar that works as a drawer on a phone
- [x] `next.config.ts` rewrite of `/api/*` so the browser sees a single origin

**Done when:** `scripts\run_api.bat` + `scripts\run_web.bat` gives a working UI at `localhost:3000`
that indexes, answers with citations, and deletes — in both languages.

## Phase 7 — Make it portfolio-grade ⬜
- [ ] **Evaluation set** — 20 questions with reference answers and expected pages
- [ ] **Metrics** — retrieval hit-rate@k, answer faithfulness, refusal correctness, p50/p95 latency
- [ ] **Model comparison** — 4B vs 8B on the same set (quality, speed, VRAM)
- [ ] **Reranker** — optional `bge-reranker` stage, measured before/after
- [ ] **Docker Compose** — app + Ollama in one command
- [ ] **CI** — GitHub Actions running pytest on push
- [ ] **API tests** — `tests/test_api.py` with `TestClient` over health and documents
- [ ] **Demo** — 30-second screen recording in the README

## Phase 8 — Stretch goals ⬜
- [ ] OCR fallback for scanned PDFs (Tesseract `fas` or a vision model)
- [ ] Multi-document chat (query across a whole library)
- [ ] Hybrid retrieval (BM25 + dense) for exact term matching
- [ ] Page thumbnails shown next to citations
- [ ] Export a conversation as Markdown
