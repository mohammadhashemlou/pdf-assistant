"""The chat endpoint turns Ollama's error body into an actionable message.

`raise_for_status()` on its own produces "400 Client Error: Bad Request", which
is what the UI showed when an embedding model ended up in the language-model
slot: the real reason ("does not support chat") was in the body and got dropped.
"""

from __future__ import annotations

from rag.ollama import _describe_error


class FakeResponse:
    def __init__(self, payload: dict | None = None, text: str = "", status: int = 400) -> None:
        self._payload = payload
        self.text = text
        self.status_code = status

    def json(self) -> dict:
        if self._payload is None:
            raise ValueError("not json")
        return self._payload


def test_embedding_model_is_named_and_a_chat_model_is_suggested():
    response = FakeResponse({"error": '"bge-m3:latest" does not support chat'})

    message = _describe_error(response, "bge-m3:latest")

    assert "embedding model" in message
    assert "chat model" in message
    assert "qwen3" in message


def test_empty_model_name_says_nothing_was_selected():
    message = _describe_error(FakeResponse({"error": "model is required"}), "")

    assert "No language model" in message


def test_other_errors_keep_the_server_detail():
    message = _describe_error(FakeResponse({"error": "something specific"}), "qwen3:4b")

    assert "something specific" in message
    assert "400" in message


def test_a_body_that_is_not_json_still_reports_something():
    message = _describe_error(FakeResponse(text="<html>oops</html>"), "qwen3:4b")

    assert "oops" in message
    assert "400" in message
