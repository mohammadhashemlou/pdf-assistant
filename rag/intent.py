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
        r"\boverview\b",
        r"\bsummar(y|ize|ise|ization)",
        r"\btl;?dr\b",
        r"موضوع\s+(اصلی|کلی)",
        r"خلاصه",
        r"درباره\s*(ی|‌ی)?\s*(چی|چه)",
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
