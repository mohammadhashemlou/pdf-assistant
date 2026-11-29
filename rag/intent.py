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
    r"^\s*(سلام|درود|وقت\s*بخیر|صبح\s*بخیر|عصر\s*بخیر|شب\s*بخیر|"
    r"hi|hello|hey|yo|good\s+(morning|afternoon|evening))\s*[!.,،؟?]*\s*$",
    re.IGNORECASE,
)
_CLOSING = re.compile(
    r"^\s*(ممنون|مرسی|متشکرم|سپاس|خداحافظ|خدانگهدار|"
    r"thanks|thank\s+you|thx|bye|goodbye)\s*[!.,،]*\s*$",
    re.IGNORECASE,
)


def is_smalltalk(question: str) -> bool:
    """Greetings and thanks are conversation, not document questions.

    Without this, "سلام" goes through retrieval, finds nothing above the
    similarity floor, and the app answers "not found in the document" — which is
    technically correct and completely wrong as a first impression.
    """

    text = question.replace("\u200c", " ").strip()
    return bool(_GREETING.match(text) or _CLOSING.match(text))
