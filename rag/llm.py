"""LLM calls: streaming answers and follow-up question rewriting."""

from __future__ import annotations

from typing import Iterator

from rag.config import Settings
from rag.ollama import OllamaClient
from rag.prompt import (
    build_chat_messages,
    build_converse_messages,
    build_messages,
    build_rewrite_messages,
)


class Answerer:
    def __init__(self, client: OllamaClient, settings: Settings) -> None:
        self.client = client
        self.settings = settings

    def stream(
        self,
        question: str,
        context: str,
        history: list[dict[str, str]] | None = None,
    ) -> Iterator[str]:
        for kind, text in self.stream_events(question, context, history):
            if kind == "content":
                yield text

    def stream_events(
        self,
        question: str,
        context: str,
        history: list[dict[str, str]] | None = None,
        model: str | None = None,
    ) -> Iterator[tuple[str, str]]:
        messages = build_messages(question, context, history)
        yield from self.client.stream_events(
            model or self.settings.llm_model,
            messages,
            num_ctx=self.settings.num_ctx,
            temperature=self.settings.temperature,
            max_tokens=self.settings.max_tokens,
        )

    def answer(
        self,
        question: str,
        context: str,
        history: list[dict[str, str]] | None = None,
    ) -> str:
        return "".join(self.stream(question, context, history)).strip()

    def chat_reply(
        self,
        question: str,
        title: str,
        history: list[dict[str, str]] | None = None,
        model: str | None = None,
    ) -> Iterator[tuple[str, str]]:
        """Answer a greeting or a thank-you without touching the document."""

        messages = build_chat_messages(question, title, history)
        yield from self.client.stream_events(
            model or self.settings.llm_model,
            messages,
            num_ctx=min(self.settings.num_ctx, 2048),
            # conversation wants some variety; grounded answers want none
            temperature=max(self.settings.temperature, 0.5),
            max_tokens=160,
        )

    def converse(
        self,
        question: str,
        title: str,
        history: list[dict[str, str]] | None = None,
        model: str | None = None,
    ) -> Iterator[tuple[str, str]]:
        """No retrieval hit: let the model chat, or admit the answer is absent.

        Buffered on purpose. A conversational reply is short, and buffering lets
        the caller swap a bare "not found" for a friendlier sentence without
        streaming the wrong thing first.
        """

        messages = build_converse_messages(question, title, history)
        yield from self.client.stream_events(
            model or self.settings.llm_model,
            messages,
            num_ctx=min(self.settings.num_ctx, 2048),
            temperature=max(self.settings.temperature, 0.4),
            max_tokens=200,
        )

    def rewrite_question(
        self, question: str, history: list[dict[str, str]], model: str | None = None
    ) -> str:
        """Turn "why did they use it?" into a self-contained search query."""

        if not history:
            return question
        try:
            rewritten = self.client.chat(
                model or self.settings.llm_model,
                build_rewrite_messages(question, history),
                num_ctx=min(self.settings.num_ctx, 2048),
                temperature=0.0,
                max_tokens=96,
            )
        except Exception:
            return question

        rewritten = rewritten.strip().strip('"').strip()
        if not rewritten or len(rewritten) > 400:
            return question
        return rewritten
