"""Thin HTTP client for a locally running Ollama server.

We talk to Ollama over plain HTTP on purpose: no SDK, no hidden magic, so every
request the app makes is visible and easy to debug.
"""

from __future__ import annotations

import json
import time
from typing import Iterator

import requests


class OllamaError(RuntimeError):
    """Raised when the local Ollama server is unreachable or misbehaving."""


def _describe_error(response, model: str) -> str:
    """Turn an Ollama error response into something a user can act on.

    `raise_for_status()` alone produces "400 Client Error: Bad Request", which
    says nothing about the cause. The two 400s worth naming are an empty model
    name and an embedding model sent to the chat endpoint — both are easy to end
    up with when a stale model name survives in the browser.
    """

    try:
        detail = str((response.json() or {}).get("error") or "")
    except ValueError:
        detail = response.text or ""
    detail = detail.strip()

    if "does not support chat" in detail:
        return (
            f"'{model}' is an embedding model, not a chat model. "
            "Pick a chat model in the sidebar — for example qwen3:4b-instruct-2507-q4_K_M."
        )
    if "model is required" in detail:
        return (
            "No language model was selected. Reload the page; if it happens again, "
            "check that Ollama reports at least one chat model: ollama list"
        )
    if detail:
        return f"Ollama rejected the request ({response.status_code}): {detail}"
    return f"Ollama rejected the request ({response.status_code}) for model '{model}'."


class OllamaClient:
    def __init__(self, host: str = "http://127.0.0.1:11434", timeout: int = 300) -> None:
        self.host = host.rstrip("/")
        self.timeout = timeout
        self._session = requests.Session()

    # ---------------------------------------------------------------- health
    def is_up(self) -> bool:
        try:
            r = self._session.get(f"{self.host}/api/tags", timeout=3)
            return r.status_code == 200
        except requests.RequestException:
            return False

    def list_models(self) -> list[str]:
        try:
            r = self._session.get(f"{self.host}/api/tags", timeout=5)
            r.raise_for_status()
        except requests.RequestException as exc:
            raise OllamaError(
                f"Cannot reach Ollama at {self.host}. Is it running? ({exc})"
            ) from exc
        data = r.json()
        return [m.get("name", "") for m in data.get("models", [])]

    def has_model(self, name: str) -> bool:
        installed = self.list_models()
        if name in installed:
            return True
        base = name.split(":")[0]
        return any(m.split(":")[0] == base for m in installed)

    # ------------------------------------------------------------- embedding
    def embed(self, model: str, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        payload = {"model": model, "input": texts}
        last_error = ""
        # A batch occasionally comes back 400 while Ollama is still swapping the
        # embedding model in or out of memory. One retry after a short pause is
        # enough, and the body of the failed response is kept for the message:
        # without it the user only sees "400 Bad Request".
        for attempt in (0, 1):
            try:
                r = self._session.post(
                    f"{self.host}/api/embed", json=payload, timeout=self.timeout
                )
            except requests.RequestException as exc:
                last_error = str(exc)
                if attempt == 0:
                    time.sleep(1.0)
                    continue
                raise OllamaError(f"Embedding request failed: {exc}") from exc

            if r.status_code == 404:
                # very old Ollama builds only expose /api/embeddings
                return [self._legacy_embed(model, t) for t in texts]
            if r.status_code == 200:
                break

            last_error = f"{r.status_code}: {r.text[:200]}"
            if attempt == 0:
                time.sleep(1.0)
                continue
            raise OllamaError(f"Embedding request failed ({last_error})")

        data = r.json()
        vectors = data.get("embeddings")
        if not vectors:
            raise OllamaError(
                f"Model '{model}' returned no embeddings. "
                f"Pull it with: ollama pull {model}"
            )
        return vectors

    def _legacy_embed(self, model: str, text: str) -> list[float]:
        r = self._session.post(
            f"{self.host}/api/embeddings",
            json={"model": model, "prompt": text},
            timeout=self.timeout,
        )
        r.raise_for_status()
        return r.json()["embedding"]

    # ------------------------------------------------------------------ chat
    def stream_events(
        self,
        model: str,
        messages: list[dict[str, str]],
        *,
        num_ctx: int = 4096,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> Iterator[tuple[str, str]]:
        """Yield ("thinking"|"content", text) pairs.

        Qwen3 and other reasoning models emit a separate `thinking` field before
        the answer. Keeping the two apart matters: reasoning must never leak into
        the answer text, but the UI still wants to show that work is happening.
        """

        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            "options": {
                "num_ctx": num_ctx,
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        try:
            with self._session.post(
                f"{self.host}/api/chat", json=payload, stream=True, timeout=self.timeout
            ) as r:
                if r.status_code == 404:
                    raise OllamaError(
                        f"Model '{model}' is not installed. Run: ollama pull {model}"
                    )
                if r.status_code != 200:
                    raise OllamaError(_describe_error(r, model))
                for line in r.iter_lines(decode_unicode=True):
                    if not line:
                        continue
                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if event.get("error"):
                        raise OllamaError(str(event["error"]))
                    message = event.get("message") or {}
                    reasoning = message.get("thinking") or ""
                    if reasoning:
                        yield "thinking", reasoning
                    piece = message.get("content") or ""
                    if piece:
                        yield "content", piece
                    if event.get("done"):
                        break
        except requests.RequestException as exc:
            raise OllamaError(f"Chat request failed: {exc}") from exc

    def chat_stream(
        self,
        model: str,
        messages: list[dict[str, str]],
        *,
        num_ctx: int = 4096,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> Iterator[str]:
        for kind, text in self.stream_events(
            model,
            messages,
            num_ctx=num_ctx,
            temperature=temperature,
            max_tokens=max_tokens,
        ):
            if kind == "content":
                yield text

    def chat(self, model: str, messages: list[dict[str, str]], **kwargs) -> str:
        return "".join(self.chat_stream(model, messages, **kwargs)).strip()
