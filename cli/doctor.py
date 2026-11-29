"""Environment doctor: tells you exactly what is missing before you start."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rag.config import load_settings  # noqa: E402
from rag.pipeline import PdfAssistant  # noqa: E402


def main() -> int:
    settings = load_settings()
    print("pdf-assistant doctor")
    print("=" * 52)
    print(f"python        : {sys.version.split()[0]}")
    print(f"data dir      : {settings.data_dir}")
    print(f"ollama host   : {settings.ollama_host}")
    print(f"llm model     : {settings.llm_model}")
    print(f"embed model   : {settings.embed_model}")
    print("-" * 52)

    ok = True
    try:
        assistant = PdfAssistant(settings)
        health = assistant.health()
    except Exception as exc:  # pragma: no cover - defensive
        print(f"[fail] cannot initialise: {exc}")
        return 1

    if not health["ollama_up"]:
        ok = False
        print("[fail] ollama is not reachable")
        print("       start it with:  ollama serve")
    else:
        print(f"[ok]   ollama reachable, {len(health['models'])} model(s) installed")

    missing = health.get("missing") or []
    if missing:
        ok = False
        for model in missing:
            print(f"[fail] model missing: {model}")
            print(f"       run:  ollama pull {model}")
    else:
        print("[ok]   required models are present")

    print(f"[info] documents indexed : {health['documents']}")
    print(f"[info] chunks in store   : {health['chunks']}")
    print("-" * 52)
    print("ready" if ok else "not ready yet")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
