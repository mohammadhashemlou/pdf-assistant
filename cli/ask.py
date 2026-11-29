"""Ask questions about an indexed PDF from the terminal.

Usage:
    python cli/ask.py
    python cli/ask.py --doc <doc_id> --question "main idea?"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rag.config import load_settings  # noqa: E402
from rag.pipeline import PdfAssistant  # noqa: E402


def _print_sources(sources) -> None:
    if not sources:
        return
    print("\n  sources:")
    for src in sources:
        section = f" / {src.section}" if src.section else ""
        print(f"   [{src.n}] page {src.page}{section}  score={src.score:.3f}")
        print(f"       {src.preview[:110]}...")


def ask_once(assistant: PdfAssistant, question: str, doc_id: str | None, history: list) -> str:
    answer = ""
    sources = []
    for event in assistant.ask(question, doc_id=doc_id, history=history):
        if event["type"] == "sources":
            sources = event["sources"]
        elif event["type"] == "token":
            sys.stdout.write(event["text"])
            sys.stdout.flush()
            answer += event["text"]
        elif event["type"] == "done":
            answer = event["answer"]
    print()
    _print_sources(sources)
    return answer


def main() -> int:
    parser = argparse.ArgumentParser(description="Chat with an indexed PDF")
    parser.add_argument("--doc", default=None, help="doc_id to restrict retrieval to")
    parser.add_argument("--question", default=None, help="ask one question and exit")
    parser.add_argument("--k", type=int, default=None, help="number of chunks to retrieve")
    args = parser.parse_args()

    assistant = PdfAssistant(load_settings())

    if args.question:
        ask_once(assistant, args.question, args.doc, [])
        return 0

    docs = assistant.registry.all()
    if docs and not args.doc:
        print("indexed documents:")
        for record in docs:
            print(f"  {record.doc_id[:12]}  {record.title}  ({record.pages}p, {record.chunks} chunks)")
        print("  tip: pass --doc <id> to restrict answers to one file\n")

    print("ask a question, or type 'exit' to quit\n")
    history: list[dict[str, str]] = []
    while True:
        try:
            question = input("you > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not question:
            continue
        if question.lower() in {"exit", "quit", ":q"}:
            break

        print("ai  > ", end="")
        try:
            answer = ask_once(assistant, question, args.doc, history)
        except Exception as exc:
            print(f"\nerror: {exc}")
            continue

        history.append({"role": "user", "content": question})
        history.append({"role": "assistant", "content": answer})
        history = history[-8:]
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
