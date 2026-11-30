# Architecture and design decisions

This document explains *why* the pipeline looks the way it does. If you are reading the code for the
first time, read this first.

## Two paths, one store

```
index:  PDF → pages → chunks → vectors → ChromaDB
ask:    question → vector → top-k → prompt → LLM → answer + sources
```

The split matters because the two operations have completely different cost profiles. Indexing a
300-page PDF takes minutes and is dominated by embedding; answering takes seconds and is dominated by
generation. Mixing them (re-processing the PDF on every question) is the most common way these projects
become unusably slow.

Indexing is idempotent: the document id is the SHA-256 of the file, so the same file is never indexed
twice unless `--force` is passed.

## Extraction

`rag/extract.py` uses PyMuPDF's `dict` output rather than plain text, because block and span
information is what makes heading detection possible. A block is treated as a heading when its font is
clearly larger than the body, or when it is mostly bold, short and unpunctuated, or when it matches a
numbered-section pattern (`2.1`, `۳-۱`, `IV.`), or when it starts with a word that only headings use
(فصل، چکیده، نتیجه‌گیری، منابع …).

Two details are worth the trouble. The **body size is measured across the whole document, weighted by
characters**, not per page: on a page of footnotes the median span size drops to the footnote size,
every paragraph then looks "larger than the body", and those paragraphs get classified as headings —
which also removed them from the chunks. A 105-page thesis lost its introduction that way. And
**boldness is a ratio, not a flag**: one bold term inside a paragraph used to be enough to turn the
paragraph into a heading.

Headings become the `section` value attached to every following chunk, and the heading line itself
stays in the chunk text. That is what lets an answer say *"page 4, Methodology"* instead of just
*"page 4"*, and it is how "what does the conclusion say?" finds a section whose body never repeats the
word "conclusion".

**Persian normalisation** happens before chunking, not after. Arabic `ي` and `ك` are the same letters as
Persian `ی` and `ک` but different code points; without normalisation a query using one form will not
match a document using the other. The same applies to Persian vs Arabic digits and to the bidi control
characters that many PDF generators embed invisibly.

## Chunking

Fixed-size chunking on characters is crude but predictable, and it is the right default when you cannot
afford a tokenizer. The rules:

- size ≈ 2400 characters (~600 tokens) — large enough to contain a complete argument, small enough that
  six of them fit comfortably in a 4k context;
- 320 characters of overlap, snapped to a sentence boundary, so a fact split across the boundary is
  still retrievable;
- sentences are never broken unless a single sentence exceeds the budget;
- chunks shorter than 180 characters are merged into their neighbour on the same page.

Every chunk stores `doc_id`, `page`, `section`, `index`. Retrieval quality depends far more on these
metadata fields than on the embedding model.

**Two texts per chunk.** The text that gets embedded is prefixed with the document title and the
section name (`"Retrieval-Augmented Generation … — 2.2 Retriever: DPR"`), because a chunk that begins
mid-argument is ambiguous on its own. The text stored for the prompt stays clean, so citations read
naturally. Measured effect: top scores for relevant questions rose from ~0.49 to ~0.54, and the
separation from irrelevant passages widened.

## Retrieval

Cosine similarity over `bge-m3` vectors, `top_k = 6`, with a `min_score = 0.45` floor. The floor exists
so that an unrelated question returns *nothing* rather than the six least-bad passages — a retrieval
miss that produces "not found" is far better than a retrieval miss that produces a confident wrong answer.

Passages are re-sorted by page before being placed in the prompt, so the model reads them in document
order and produces a coherent answer instead of a shuffled one.

### The question similarity search cannot answer

"What is the main idea of this paper?" has no neighbourhood in vector space. Measured on a real paper,
the abstract scored 0.42 against that question while "the price of bread today" scored 0.42 as well —
the ranking was pure noise, and the six retrieved passages were the acknowledgements and the
references.

`rag/intent.py` detects this class of question (Persian and English, and it deliberately backs off
when the question names a chapter or page, since "summarize chapter 3" is a *targeted* request).
Those questions are answered from **coverage instead of relevance**: the opening of the document plus
evenly spaced passages across it, up to eight, each keeping its real page number. It is not a
map-reduce summariser — it is a sample of the document that a small model can summarise honestly,
with pages you can check.

## Prompting

`rag/prompt.py` holds the single most important file in the project. The rules it enforces:

1. use only the supplied context;
2. if the answer is absent, say so — do not fill the gap with general knowledge;
3. cite the page for every claim;
4. keep the document's own terminology;
5. answer in the language of the question;
6. be concise.

Rule 2 is what turns a chatbot into a document assistant. It is also the rule small models break most
often, which is why `looks_like_refusal()` exists — the UI can flag a refusal instead of presenting it
as an answer.

## Three kinds of message

`PdfAssistant.ask()` routes every message to one of three paths, and getting this wrong is what makes
a document assistant feel broken:

| Message | Path | Result |
|---|---|---|
| A document question that retrieval can answer | grounded prompt + context | answer with page citations |
| A greeting, thanks, small talk | `is_smalltalk()` → chat prompt | one friendly sentence |
| Anything else | no hits → `converse()` → model decides | chat, or the refusal line |

The third row exists because a fixed greeting list can never cover how people actually open a
conversation ("چخبر", "چطوری داداش", "خسته نباشی"), and every missing phrase used to come back as
"not found in the document" — technically correct, terrible as a first impression. So when retrieval
finds nothing, the model is asked whether the message was a document question at all. It gets no
passages, and the prompt forbids answering from its own knowledge, so the failure mode is a refusal,
not a hallucination.

`is_smalltalk()` therefore does not enumerate greetings. It strips the greeting *tokens* and treats
the message as conversation only if at most two words are left **and** none of them is a request word
— "سلام، خلاصه بده" is still a request.

## Citations

Page numbers are **not** generated by the model. They come from the metadata of the retrieved chunks and
are rendered by the UI independently of the text. The model is asked to cite pages too, but if it
misremembers one, the sources panel underneath still shows the truth. Never let a 4B model be the only
source of a citation.

## Conversation memory

Two mechanisms, deliberately separate:

- **Verbatim history** — the last four turns go into the prompt, giving the model conversational context.
- **Query rewriting** — before retrieval, a short non-streaming call rewrites "why did they use it?"
  into "why did the authors use NSGA-II in this paper?". Without this, retrieval searches for the
  pronoun and returns noise. With it, follow-up questions work.

The rewrite is cheap (≤96 tokens, temperature 0) and falls back silently to the original question on any
error.

## Why no LangChain

The whole pipeline is roughly 400 lines of ordinary Python. Writing it directly means every step is
inspectable, debuggable and explainable — and it avoids a dependency whose abstractions change between
minor versions. If the project later needs agentic tool use or many document loaders, that is the point
to reconsider.

## Why Ollama for embeddings too

`bge-m3` could run through `sentence-transformers`, but that pulls in PyTorch and CUDA wheels (~2.5 GB)
for a single model call. Ollama already runs locally, exposes `/api/embed`, and keeps all model files in
one place. One runtime, one update path, one set of GPU settings.
