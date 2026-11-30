from __future__ import annotations

import pytest

from rag.intent import is_overview_request


@pytest.mark.parametrize(
    "question",
    [
        "What is the main idea of this paper?",
        "What is this document about?",
        "Give me an overview",
        "summarize the file",
        "موضوع اصلی این فایل چیه؟",
        "یک خلاصه بده",
        "این مقاله درباره چیست؟",
    ],
)
def test_overview_questions_are_detected(question):
    assert is_overview_request(question) is True


@pytest.mark.parametrize(
    "question",
    [
        "Which retriever does RAG use?",
        "فصل سوم رو خلاصه کن",
        "Summarize chapter 3",
        "صفحه 12 درباره چیست؟",
        "What does section 4.2 say about training?",
        "",
    ],
)
def test_targeted_questions_are_not_overview(question):
    assert is_overview_request(question) is False


@pytest.mark.parametrize(
    "question",
    [
        "سلام",
        "درود",
        "سلام!",
        "ممنون",
        "خداحافظ",
        "hello",
        "Hi!",
        "thanks",
        # the greeting is not always the whole message
        "چخبر",
        "چطوری؟",
        "چطوری داداش",
        "سلام، وقتت بخیر",
        "خسته نباشی",
        "ممنون از توضیحاتت",
        "how are you doing today?",
    ],
)
def test_greetings_are_smalltalk(question):
    from rag.intent import is_smalltalk

    assert is_smalltalk(question) is True


@pytest.mark.parametrize(
    "question",
    [
        "سلام، موضوع این چیه؟",
        "الگوریتم ژنتیک چیست؟",
        "ممنون، حالا فصل ۳ را بگو",
        # a greeting plus a real request is still a request
        "سلام، خلاصه بده",
        "سلام، قیمت نفت چیه؟",
    ],
)
def test_real_questions_are_not_smalltalk(question):
    from rag.intent import is_smalltalk

    assert is_smalltalk(question) is False
