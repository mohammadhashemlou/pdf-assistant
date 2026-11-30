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
   Cite the page only: never write the passage number, the word "Source", or the label itself.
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

# Greetings used to be answered from a few-shot list, and the model copied the
# nearest example word for word: "چخبر" and "چطوری؟" both came back as the same
# canned sentence. Instructions with no example to copy give a reply that
# actually varies, which is the whole point of a chat interface.
CHAT_PROMPT_FA = """تو دستیار یک برنامه‌ی چت با PDF هستی. کاربر سند «{title}» را باز کرده و الان فقط سلام، احوال‌پرسی، تشکر یا خداحافظی می‌کند.
با یک جمله‌ی کوتاه، خودمانی و فارسی جواب بده و اگر مناسب بود تعارف کن که آماده‌ی پاسخ به سؤال‌های او درباره‌ی سند هستی.
خودت را معرفی نکن، درباره‌ی سند چیزی نگو، و بیشتر از دو جمله ننویس.
"""

CHAT_PROMPT_EN = """You are the assistant inside a local PDF chat app. The user has opened the document "{title}" and is only greeting you, thanking you or saying goodbye.
Reply with one short, friendly sentence in English. For a greeting, add that you are ready for their questions about the document.
Do not introduce yourself, do not say anything about the document's content, and keep it to two sentences at most.
"""

# Used when retrieval found nothing: instead of refusing outright, let the model
# decide whether the message was a document question at all. A fixed list of
# greetings can never cover the way people actually open a conversation
# ("چخبر", "چطوری", "خوبی؟"), and adding one phrase at a time is a losing game.
CONVERSE_PROMPT_FA = """تو دستیار یک برنامه‌ی چت با PDF هستی. کاربر سند «{title}» را باز کرده است و هیچ بخشی از سند در اختیار تو نیست.

پیام کاربر را بخوان و یکی از این دو کار را بکن:

۱) اگر پیام سلام، احوال‌پرسی، تشکر، خداحافظی، شوخی، یا سؤالی درباره‌ی خودت و این برنامه است:
   با یک یا دو جمله‌ی کوتاه و خودمانی فارسی جواب بده.
۲) اگر پیام سؤالی است که جوابش در سند است، یا هر چیزی که بدون سند نمی‌دانی:
   فقط و فقط این جمله را بنویس و هیچ چیز دیگری اضافه نکن: {refusal}

هیچ‌وقت از دانش خودت جواب نده و حدس نزن سند چه می‌گوید. خودت را هم معرفی نکن.

نمونه‌ها (برای تشخیص مرز، نه برای تکرار):
سلام -> (یک جمله‌ی کوتاه و خودمانی)
قیمت نفت چیه؟ -> {refusal}
"""

CONVERSE_PROMPT_EN = """You are the assistant inside a local PDF chat app. The user has opened the document "{title}", and no passage from it is available to you.

Read the message and do exactly one of these two things:

1) If it is a greeting, small talk, thanks, a goodbye, a joke, or a question about you or the app:
   answer with one or two short, friendly sentences.
2) If it is a question that the document would answer, or anything you cannot answer without it:
   write exactly this and nothing else: {refusal}

Never answer from your own knowledge. Never guess what the document says. Do not introduce yourself.

Examples (to show the boundary, not to copy):
hello -> (one short, friendly sentence)
what is the price of oil? -> {refusal}
"""


def build_converse_messages(
    question: str,
    title: str,
    history: list[dict[str, str]] | None = None,
    persian: bool | None = None,
) -> list[dict[str, str]]:
    """Prompt for the no-retrieval path: chat, or admit the answer is absent."""

    if persian is None:
        persian = is_persian(question)
    template = CONVERSE_PROMPT_FA if persian else CONVERSE_PROMPT_EN
    system = template.format(
        title=title or ("این سند" if persian else "the document"),
        refusal="در متن پیدا نشد." if persian else "Not found in the document.",
    )
    messages: list[dict[str, str]] = [{"role": "system", "content": system}]
    for turn in [t for t in (history or []) if t.get("role") in {"user", "assistant"}][-4:]:
        messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append({"role": "user", "content": question.strip()})
    return messages


def build_chat_messages(
    question: str,
    title: str,
    history: list[dict[str, str]] | None = None,
    persian: bool | None = None,
) -> list[dict[str, str]]:
    if persian is None:
        persian = is_persian(question)
    template = CHAT_PROMPT_FA if persian else CHAT_PROMPT_EN
    system = template.format(
        title=title or ("این سند" if persian else "the document"),
    )
    messages: list[dict[str, str]] = [{"role": "system", "content": system}]
    for turn in [t for t in (history or []) if t.get("role") in {"user", "assistant"}][-4:]:
        messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append({"role": "user", "content": question.strip()})
    return messages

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
    """Say 'not found' in the language the question was asked in.

    The first sentence is the machine-readable marker that `looks_like_refusal`
    depends on; the second one is for the human reading it.
    """

    if is_persian(question):
        return "در متن پیدا نشد. اگر با عبارت دیگری بپرسی، دوباره جستجو می‌کنم."
    return "Not found in the document. Try rephrasing it and I'll search again."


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
