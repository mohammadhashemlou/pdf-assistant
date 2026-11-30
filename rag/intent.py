"""Cheap intent detection.

One class of question cannot be answered by similarity search at all: "what is
this document about?". Every passage is equally (un)related to that sentence, so
vector search returns noise. Those questions need coverage of the whole document
instead of a top-k neighbourhood, and this module is what decides that.
"""

from __future__ import annotations

import re

_SUMMARY = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bmain\s+(idea|point|topic|theme|argument|message)",
        r"\bwhat\s+is\s+(this|the)\s+(document|paper|file|pdf|book|article)\s+about",
        r"\bwhat(?:'s|\s+is)\s+(this|it)\s+(pdf|file|document|paper|book)\b",
        r"\boverview\b",
        r"\bsummar(y|ize|ise|ization)",
        r"\btl;?dr\b",
        # Persian: "این پی دی اف چیه؟" / "این فایل درباره چیست؟"
        r"(این|آن)\s*(پی\s*دی\s*اف|pdf|فایل|سند|مقاله|کتاب|جزوه|مستند|متن)\s*(درباره|در\s*مورد|چیه|چیست)",
        r"(پی\s*دی\s*اف|pdf|فایل|سند|مقاله|کتاب|جزوه|مستند|متن)\s*(چیه|چیست)[\s?؟]*$",
        r"درباره\s*(ی|‌ی)?\s*(چیست|چیه|چی|چه)\s*(است|هست)?[\s?؟]*$",
        r"در\s*مورد\s*(چیست|چیه|چی|چه)\s*(است|هست)?[\s?؟]*$",
        r"موضوع\s+(اصلی|کلی)",
        r"خلاصه",
        r"چه\s+می\s*گوید",
        r"کلیات",
        r"مرور\s+کلی",
    )
]

# If the question points at a specific place, a whole-document overview is wrong.
_LOCATOR = re.compile(
    r"(فصل|بخش|صفحه|قسمت|پیوست|chapter|section|page|part|appendix)\s*[0-9\u06f0-\u06f9\u0660-\u0669]"
    r"|فصل\s+(اول|دوم|سوم|چهارم|پنجم|ششم|آخر)"
    r"|chapter\s+(one|two|three|four|five|first|second|third|last)",
    re.IGNORECASE,
)


def is_overview_request(question: str) -> bool:
    # ZWNJ (U+200C) is a letter-level separator in Persian, not whitespace, so
    # "می‌گوید" would never match a \s+ pattern. Normalising it first keeps the
    # patterns readable.
    text = question.replace("\u200c", " ").strip()
    if not text or _LOCATOR.search(text):
        return False
    return any(pattern.search(text) for pattern in _SUMMARY)


_GREETING = re.compile(
    r"^\s*(سلام|درود|سلام\s*علیکم|وقت\s*بخیر|صبح\s*بخیر|عصر\s*بخیر|شب\s*بخیر|"
    r"چه\s*خبر|چخبر|چه\s*خبری|چطوری|چطورید|چطورین|خوبی|خوبید|حالت\s*چطوره|"
    r"hi|hello|hey|yo|sup|what'?s\s*up|how\s+are\s+you|how'?s\s+it\s+going|"
    r"good\s+(morning|afternoon|evening))\s*[!.,،؟?]*\s*$",
    re.IGNORECASE,
)
_CLOSING = re.compile(
    r"^\s*(ممنون|مرسی|متشکرم|سپاس|دستت\s*درد\s*نکنه|خداحافظ|خدانگهدار|خدافظ|"
    r"فعلا|thanks|thank\s+you|thx|bye|goodbye)\s*[!.,،]*\s*$",
    re.IGNORECASE,
)

# A greeting is rarely just "سلام". People open with "چطوری داداش", "سلام،
# وقتت بخیر", "خسته نباشی" — and every wording that is not in a list becomes a
# bug report ("it said not-found to my hello"). So the list only has to name the
# greeting *tokens*: strip them, and if at most one word is left the message was
# conversation. "سلام، خلاصه بده" keeps two content words and stays a question.
_GREETING_TOKENS = re.compile(
    r"(?<!\S)(?:"
    r"سلام|سلام\s+علیکم|علیکم\s+سلام|درود|"
    r"وقت\s+بخیر|وقتت\s+بخیر|وقت\s+شما\s+بخیر|صبح\s+بخیر|ظهر\s+بخیر|عصر\s+بخیر|شب\s+بخیر|"
    r"چه\s+خبر|چه\s+خبری|چخبر|چطوری|چطورید|چطورین|چطوره|حالت\s+چطوره|حال\s+شما|"
    r"خوبی|خوبید|خوبین|خسته\s+نباشی|خسته\s+نباشید|"
    r"ممنون|مرسی|متشکرم|سپاس|دستت\s+درد\s+نکنه|لطف\s+داری|"
    r"خداحافظ|خدانگهدار|خدافظ|فعلا|بای|"
    r"hi|hello|hey|yo|sup|what'?s\s+up|how\s+are\s+you|how'?s\s+it\s+going|"
    r"good\s+(?:morning|afternoon|evening)|thanks|thank\s+you|thx|bye|goodbye"
    r")(?!\S)",
    re.IGNORECASE,
)
_LEFTOVER = re.compile(r"[!.,،؛:؟?…\-–\s]+")

# What is left after the greeting tokens is allowed to be a word or two of
# politeness ("داداش", "از توضیحاتت"), but a request word means the message is a
# real question wearing a greeting: "سلام، خلاصه بده" must still be answered.
_REQUEST = re.compile(
    r"(?<!\S)(?:"
    r"بده|بدهید|بگو|بگویید|بگین|کن|کنید|بنویس|نشان|بیشتر|"
    r"توضیح|خلاصه|تحلیل|مقایسه|فهرست|"
    r"چیه|چیست|چرا|چگونه|کجا|چند|چقدر|کی|چه"
    r"|what|why|how|which|when|where|who|explain|summar\w*|describe|list|tell|give|show"
    r")(?!\S)",
    re.IGNORECASE,
)


def is_smalltalk(question: str) -> bool:
    """Greetings and thanks are conversation, not document questions.

    Without this, "سلام" goes through retrieval, finds nothing above the
    similarity floor, and the app answers "not found in the document" — which is
    technically correct and completely wrong as a first impression.
    """

    text = question.replace("\u200c", " ").strip()
    if not text:
        return False
    if _GREETING.match(text) or _CLOSING.match(text):
        return True
    if not _GREETING_TOKENS.search(text):
        return False
    rest = _LEFTOVER.sub(" ", _GREETING_TOKENS.sub(" ", text)).strip()
    if len(rest.split()) > 2:
        return False
    return not _REQUEST.search(rest)
