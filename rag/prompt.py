"""Prompt templates.

The system prompt is the single most effective anti-hallucination control in
this project. It is deliberately blunt: answer only from context, cite pages,
and refuse when the answer is absent.
"""

from __future__ import annotations

import re

SYSTEM_PROMPT = """You are a careful document assistant. You answer ONLY from the numbered context passages supplied below.

Rules:
1. Use only the context. Never use outside knowledge, even when you are sure of the answer.
2. If the context does not contain the answer, reply with exactly this and nothing else:
   "در متن پیدا نشد." or "Not found in the document." (match the question language)
   Never guess and never fill the gap with general knowledge.
3. Cite the page for every factual claim, using the page number printed in the passage label.
   Write the citation in the language of your answer, even though the labels themselves are in Persian:
   (صفحه 12) for a Persian answer, (page 12) for an English answer.
4. Reuse the document's own terminology for technical terms. Do not invent names, numbers, dates or citations.
5. Answer in the same language as the question. Persian question -> Persian answer. English question -> English answer.
6. Be concise: one to four short paragraphs, or a bulleted list when the question asks for one.
   No preamble, no restating the question, no phrases like "based on the provided context".
"""

REWRITE_PROMPT = """You rewrite follow-up questions into standalone questions for a document search engine.

Rules:
- Use the conversation to resolve pronouns and ellipsis (it, they, that method, this algorithm).
- Keep the original language.
- Keep it short and searchable. Do not answer the question. Do not add information.
- Output the rewritten question only, on a single line, with no quotes and no prefix.
"""

NOT_FOUND_MARKERS = (
    "در متن پیدا نشد",
    "پیدا نشد",
    "not found in the document",
    "not found",
)

MAX_HISTORY_TURNS = 4

_PERSIAN = re.compile(r"[\u0600-\u06FF]")


def is_persian(text: str) -> bool:
    return bool(_PERSIAN.search(text))


def refusal_message(question: str) -> str:
    """Say 'not found' in the language the question was asked in."""

    if is_persian(question):
        return "در متن پیدا نشد. برای این سؤال بخش مرتبطی در سند پیدا نشد."
    return "Not found in the document. No passage in this PDF is relevant to that question."


def build_messages(
    question: str,
    context: str,
    history: list[dict[str, str]] | None = None,
) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]

    turns = [t for t in (history or []) if t.get("role") in {"user", "assistant"}]
    for turn in turns[-MAX_HISTORY_TURNS * 2:]:
        messages.append({"role": turn["role"], "content": turn["content"]})

    messages.append(
        {
            "role": "user",
            "content": f"### Context\n{context}\n\n### Question\n{question.strip()}",
        }
    )
    return messages


def build_rewrite_messages(
    question: str,
    history: list[dict[str, str]] | None = None,
) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = [{"role": "system", "content": REWRITE_PROMPT}]
    for turn in [t for t in (history or []) if t.get("role") in {"user", "assistant"}][-4:]:
        messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append({"role": "user", "content": question.strip()})
    return messages


def looks_like_refusal(answer: str) -> bool:
    lowered = answer.strip().lower()
    return any(marker in lowered for marker in NOT_FOUND_MARKERS) and len(lowered) < 160
