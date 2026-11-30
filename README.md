# PDF Assistant — local RAG chat over your PDFs

Ask questions about any PDF and get answers **grounded in the document**, with the page number cited.
Everything runs on your own machine: no API keys, no cloud, no per-token cost.

> **Status:** working end to end — index a PDF, ask in Persian or English, get cited answers.
> Evaluation and packaging are tracked in [docs/ROADMAP.md](docs/ROADMAP.md).

![PDF Assistant answering a question about a paper, with a sources panel](docs/screenshot.png)

![The same app in Persian, right-to-left, with a document list and per-answer sources](docs/screenshot-fa.png)

---

## Why RAG instead of pasting the PDF into the model?

A 400-page PDF is far larger than any context window you can afford to fill on every question — and
stuffing it in is slow, expensive and inaccurate. RAG inverts the problem:

1. the document is processed **once** into small, overlapping chunks;
2. each chunk is turned into a vector and stored locally;
3. a question retrieves only the handful of chunks that actually matter;
4. the model sees ~6 passages instead of 400 pages.

Result: fast answers, tiny memory footprint, and — most importantly — an answer you can **verify**,
because every claim points at a page.

## Architecture

```mermaid
flowchart LR
    subgraph index["Index — once per file"]
        A[PDF] --> B[Text extraction<br/>PyMuPDF]
        B --> C[Chunking<br/>+ page & section metadata]
        C --> D[Embeddings<br/>bge-m3 via Ollama]
        D --> E[(ChromaDB)]
    end

    subgraph query["Answer — every question"]
        Q[Question] --> R[Embed question]
        R --> S[Top-k retrieval<br/>cosine]
        S --> T[Prompt assembly<br/>numbered passages]
        T --> U[Local LLM<br/>Qwen3 via Ollama]
        U --> V[Answer + page citations]
    end

    E --> S
```

Two separate paths is the key design decision: the expensive work happens once, and questions stay fast.
Indexing is also cached by file hash, so re-uploading the same PDF is free.

On top of the pipeline sit two interchangeable frontends — pick one, they share the same `rag/` code:

```mermaid
flowchart LR
    R[rag.pipeline] --> A[api/<br/>FastAPI + SSE]
    R --> S[app/<br/>Streamlit]
    A --> W[web/<br/>Next.js + React]
```

## Features

- **Fully local** — Ollama only, no outbound requests, works offline.
- **Page-level citations** — every retrieved passage carries `page` and `section`, shown under the answer.
- **Strict grounding** — the system prompt forbids outside knowledge; if the answer is not in the
  document the assistant says so instead of guessing.
- **Conversational** — greetings and small talk are answered as conversation instead of
  "not found in the document", and a message that is neither is handed to the model with no context,
  so it can either chat back or admit the document does not cover it.
- **Bilingual UI** — one toggle switches the whole interface between Persian (RTL, sidebar on the right)
  and English (LTR), and answers follow the language of the question. The Persian side is Persian all
  the way down: numbers, the ⋮ menu and the uploader chrome are translated, not just the labels.
- **Two frontends, one pipeline** — a React/Next.js app (`web/`) over a FastAPI service (`api/`) for
  proper component-level control, plus a single-file Streamlit UI (`app/`) that needs no Node toolchain.
- **Light and dark themes** — a switch in the sidebar swaps the palette at runtime; the choice sticks.
- **Persian-aware text normalisation** — Arabic `ي`/`ك` → Persian `ی`/`ک`, Persian/Arabic digits,
  bidi control characters and tatweel are cleaned before embedding.
- **Follow-up questions** — short questions like "why did they use it?" are rewritten into standalone
  queries before retrieval, so conversation context survives.
- **Caching** — a document is indexed once, keyed by SHA-256 of the file.

## Requirements

| Component | Version | Notes |
|---|---|---|
| Python | 3.10+ | tested on 3.13 |
| [Ollama](https://ollama.com/download) | latest | runs the LLM and the embedding model |
| Node.js | 20+ | only for the React frontend (`web/`) |
| Disk | ~5 GB | models + vector store |
| GPU | optional | 8 GB VRAM comfortably runs a 4B model |

## Quick start

```bash
# 1. install Ollama, then pull the two models (one time, ~3.7 GB total)
ollama pull qwen3:4b-instruct-2507-q4_K_M
ollama pull bge-m3

# 2. python environment
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt

# 3. sanity check: is Ollama up, are the models there?
python cli/doctor.py

# 4. index a PDF and ask something
python cli/index_pdf.py data/pdfs/your-file.pdf
python cli/ask.py

# 5a. React frontend — two terminals, two windows
scripts\run_api.bat            # FastAPI + SSE on http://127.0.0.1:8000
scripts\run_web.bat            # Next.js on http://localhost:3000
# then open http://localhost:3000

# 5b. or the single-file Streamlit UI (no Node needed)
streamlit run app/streamlit_app.py
```

The two frontends are interchangeable — both talk to the same `rag/` pipeline and the same vector
store, so documents you index in one show up in the other. `run_web.bat` runs `npm install` on first
use; on macOS or Linux start the two servers by hand:

```bash
.venv/bin/uvicorn api.main:app --port 8000 --reload   # terminal 1
cd web && npm install && npm run dev                  # terminal 2
```

### Keeping models inside the project

By default Ollama stores models in `%USERPROFILE%\.ollama\models`. To keep everything in one folder,
point `OLLAMA_MODELS` at `./models` before pulling:

```bat
setx OLLAMA_MODELS "D:\path\to\pdf-assistant\models"
```

Then start the server with `scripts\run_ollama.bat`, which sets the variable for you and prints the
resolved path. The `models/` folder is git-ignored.

## Getting the models

**This repository contains no model weights.** That is deliberate, not an oversight:

- the two models are **~3.7 GB** of binary blobs; GitHub rejects files over 100 MB and Git LFS
  charges for bandwidth, so shipping them in git would make the repo unusable;
- the `models/` folder is listed in `.gitignore`, so a fresh clone starts empty;
- model files are machine-specific downloads, like `node_modules` — you fetch them, you don't version them.

A fresh clone therefore needs **two commands** before it can answer anything:

```bash
ollama pull qwen3:4b-instruct-2507-q4_K_M   # 2.5 GB — the language model
ollama pull bge-m3                          # 1.2 GB — the embedding model
```

Then confirm the setup:

```bash
python cli/doctor.py     # prints "ready" when both models and the server are found
```

If a model is missing, the app does not fail silently — the sidebar shows exactly which one is absent
and the command that installs it.

### Where the files actually go

By default Ollama writes to `%USERPROFILE%\.ollama\models`. To keep everything inside the project,
point `OLLAMA_MODELS` at `./models` before pulling:

```bat
setx OLLAMA_MODELS "D://path//to//pdf-assistant//models"
```

`scripts\run_ollama.bat` sets that variable for the current session and prints the resolved path, so
you can start the server without touching environment variables by hand.

| What | Size | In git? |
|---|---|---|
| Model weights (`models/`) | ~3.7 GB | no — `.gitignore` |
| Vector store (`data/chroma/`) | a few MB | no — rebuilt by indexing |
| Your PDFs (`data/pdfs/`) | your files | no |
| Source code | < 1 MB | yes |

## Models

| Model | Size | Role |
|---|---|---|
| `qwen3:4b-instruct-2507-q4_K_M` | ~2.5 GB | **default** — non-thinking instruct model, answers directly |
| `bge-m3` | ~1.2 GB | multilingual embeddings, 1024 dimensions, strong on Persian |
| `qwen3:8b` | ~5.2 GB | better reasoning and summarising, slower, tight on 8 GB VRAM |
| `qwen3:4b` | ~2.5 GB | thinking variant — see the note below before using it |

Swap them without touching code:

```bash
set LLM_MODEL=qwen3:8b        # Windows cmd
# export LLM_MODEL=qwen3:8b   # bash
```

> **Why not the thinking variant?** Qwen3's hybrid models emit a `<think>` block before answering.
> Measured on a 4B model here, a single RAG question burned **1022 of 1024** output tokens on
> reasoning and returned an empty answer. The chat template shipped with `qwen3:4b` always opens the
> think block, so it cannot be disabled through the API. The `-instruct-2507` build has no think
> block at all: same size, roughly 4x faster, and it follows the grounding prompt more literally.

## Configuration

Copy `.env.example` to `.env`. Everything is optional.

| Variable | Default | Meaning |
|---|---|---|
| `OLLAMA_HOST` | `http://127.0.0.1:11434` | Ollama endpoint |
| `LLM_MODEL` | `qwen3:4b` | chat model |
| `EMBED_MODEL` | `bge-m3` | embedding model |
| `NUM_CTX` | `4096` | context window; raise only if you have VRAM to spare |
| `MAX_TOKENS` | `1024` | answer budget; Qwen3 spends part of it on internal reasoning |
| `TEMPERATURE` | `0.2` | lower = more literal answers |
| `TOP_K` | `6` | passages retrieved per question — see the note below |
| `MIN_SCORE` | `0.45` | drop weak matches (cosine similarity) |
| `CHUNK_SIZE` | `1400` | characters per chunk (~600 tokens) |
| `CHUNK_OVERLAP` | `320` | characters shared between neighbours |
| `REWRITE_FOLLOWUPS` | `1` | rewrite follow-up questions before retrieval |

### What `TOP_K` actually does

A 300-page thesis contains roughly 1,800 chunks. Sending all of them to a 4B model is impossible: the
context window is 4,096 tokens, which holds about six of them.

So for every question the retriever ranks all chunks by cosine similarity and keeps the best `TOP_K`.
Those six — about 5,600 characters — are the *only* thing the model sees. Lowering it to 3 makes
answers faster and more focused but risks missing a second relevant section; raising it to 10 gives
broader coverage at the cost of speed, and small models start losing the thread in longer contexts.
Six is the balance point for a 4B model at `num_ctx=4096`.

## Project layout

```
rag/
  extract.py    PDF → pages/paragraphs, Persian normalisation, heading detection
  chunk.py      paragraphs → overlapping chunks with page + section metadata
  embed.py      batched embeddings through Ollama
  store.py      ChromaDB persistence and cosine search
  retrieve.py   search + numbered context assembly
  prompt.py     the grounding prompt (the main anti-hallucination control)
  llm.py        streaming answers, follow-up rewriting
  pipeline.py   orchestration: index_pdf(), ask()
api/
  main.py       FastAPI: /api/health, /api/documents, /api/ask (SSE)
web/
  app/          Next.js App Router pages, layout, global styles
  components/   Sidebar, Chat, Sources, AppShell
  lib/          api client, i18n strings, types, model helpers
app/            Streamlit UI (the single-file alternative)
cli/            doctor, index, interactive chat
scripts/        run_ollama.bat, run_api.bat, run_web.bat
tests/          unit tests (pytest)
```

## The React frontend

`web/` is a Next.js 15 / React 19 / TypeScript app. The Python side never renders HTML — `api/`
exposes the pipeline over HTTP and `web/` consumes it.

| Piece | What it does |
|---|---|
| `POST /api/ask` | Server-Sent Events: `sources` → `thinking` → `token`* → `done` |
| `POST /api/documents` | upload + index, streamed as `progress` events |
| `GET /api/documents` | the registry: page count, chunk count, date |
| `DELETE /api/documents/{id}` | remove a document and its vectors |
| `GET /api/health` | Ollama reachability, installed models, totals |

`next.config.ts` rewrites `/api/*` to the FastAPI origin, so the browser sees one origin and there is
no CORS setup to get wrong. Point it elsewhere with `API_ORIGIN`:

```bash
API_ORIGIN=http://192.168.1.20:8000 npm run dev
```

Why React instead of staying on Streamlit: the whole UI is now ordinary components with real state,
so a new control is a few lines of JSX rather than a CSS override aimed at Streamlit's generated DOM.
The Streamlit app remains in `app/` for anyone who wants the zero-dependency path.

## Troubleshooting

**`ollama.com` returns `403 Forbidden`**

The download page is blocked in some regions (the API and model registry are not). The website is
never required — install from a terminal instead:

```bat
winget install -e --id Ollama.Ollama --accept-package-agreements --accept-source-agreements
```

Or take the installer straight from GitHub, which is usually reachable:
[github.com/ollama/ollama/releases/latest](https://github.com/ollama/ollama/releases/latest) → `OllamaSetup.exe`.

Model downloads do **not** go through `ollama.com`; they use `registry.ollama.ai`, so `ollama pull`
normally works even when the website is blocked.

**`ollama pull` hangs or times out**

If your network requires a proxy, point Ollama at it before pulling:

```bat
set HTTPS_PROXY=http://127.0.0.1:PORT
ollama pull qwen3:4b
```

**`doctor.py` says Ollama is not reachable**

Ollama must be running. On Windows it starts with the app; otherwise run `ollama serve` in a separate
terminal and leave it open.

## Testing

```bash
pip install -r requirements-dev.txt
pytest
```

Extraction, chunking and prompt assembly are covered by unit tests that need neither Ollama nor a GPU.

## Measured on this machine

Numbers from the reference setup: RTX 4060 Laptop (8 GB), i7-14650HX, 16 GB RAM.
Test document: an 18-page arXiv paper (68,588 characters of extracted text).

| Step | Result |
|---|---|
| Extraction | 19 pages, 68,588 chars, ~1s |
| Chunking | 88 chunks, avg 937 chars, page + section on every chunk |
| Indexing (extract + embed + store) | **5.7 s** |
| Answer latency (warm model) | **~3 s** for a 2-sentence cited answer |
| Retrieval scores, relevant question | 0.50 – 0.54 cosine |
| Retrieval scores, unrelated question | 0.33 – 0.42 → filtered by the 0.45 floor |
| Out-of-document question | refused, 0 sources, no hallucination |

## Known limitations

- **Scanned PDFs are rejected**, not silently mishandled — they need OCR, which this version does not include.
- **Tables and formulas** extract poorly with PyMuPDF; expect degraded answers on table-heavy pages.
- **Page numbers** come from the PDF page index, not from a printed page number in the footer.
- **Small models** can still be confidently wrong; the sources panel is there so you can check.

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md). Next up: a 20-question evaluation set with retrieval hit-rate
and faithfulness numbers, a reranker, and Docker packaging.

## License

MIT — see [LICENSE](LICENSE).

---

## راهنمای فارسی

**این پروژه چیست؟** یک برنامه محلی که PDF را می‌خواند و به سؤال‌های تو درباره‌ی همان فایل جواب می‌دهد،
با ذکر شماره صفحه. هیچ API و هزینه‌ای ندارد.

**سه قدم برای اجرا:**

1. Ollama را از [ollama.com/download](https://ollama.com/download) نصب کن، بعد در cmd بزن:
   ```
   ollama pull qwen3:4b
   ollama pull bge-m3
   ```
2. در پوشه پروژه: `python -m venv .venv` و بعد `.venv\Scripts\activate` و `pip install -r requirements.txt`
3. یکی از دو رابط را بالا بیاور:
   - **رابط React:** دو پنجره‌ی cmd باز کن، در اولی `scripts\run_api.bat` و در دومی `scripts\run_web.bat`
     را اجرا کن، بعد `http://localhost:3000` را باز کن. (برای این راه Node.js 20 به بالا لازم است و
     یک‌بار هم `cd web` و `npm install`.)
   - **رابط Streamlit:** `streamlit run app/streamlit_app.py`

هر دو رابط به یک انبار برداری وصل‌اند، پس فایلی که در یکی ایندکس کنی در دیگری هم هست.

مدل‌ها فقط یک‌بار دانلود می‌شوند و بعد از آن همه‌چیز آفلاین کار می‌کند.
