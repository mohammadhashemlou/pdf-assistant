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
2. If the context does not contain the answer, reply with exactly this and nothing else: {refusal}
   Never guess and never fill the gap with general knowledge.
3. Cite the page for every factual claim, using the page number printed in the passage label.
   Always write the citation exactly like this: {cite}
4. Reuse the document's own terminology for technical terms. Do not invent names, numbers, dates or citations.
5. Write the entire answer in {language}, whatever language the context passages are in.
6. Be concise: one to four short paragraphs, or a bulleted list when the question asks for one.
   No preamble, no restating the question, no phrases like "based on the provided context".
"""


def system_prompt(persian: bool) -> str:
    """Fill the language-dependent slots of the system prompt.

    Hard-coding both citation formats in one prompt does not work: the model
    copies whichever example it saw last, so English answers came back with
    Persian citations. One format at a time fixes it.
    """

    return SYSTEM_PROMPT.format(
        refusal="در متن پیدا نشد." if persian else "Not found in the document.",
        cite="(صفحه 12)" if persian else "(page 12)",
        language="Persian" if persian else "English",
    )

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
    persian: bool | None = None,
) -> list[dict[str, str]]:
    if persian is None:
        persian = is_persian(question)
    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt(persian)}]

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
