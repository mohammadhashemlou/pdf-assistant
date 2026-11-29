"""Index a PDF from the command line.

Usage:
    python cli/index_pdf.py "data/pdfs/book.pdf"
    python cli/index_pdf.py "data/pdfs/book.pdf" --force
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rag.config import load_settings  # noqa: E402
from rag.pipeline import PdfAssistant  # noqa: E402


def _progress(stage: str, done: int, total: int) -> None:
    if total <= 0:
        return
    pct = int(done * 100 / total)
    bar = "#" * (pct // 4) + "." * (25 - pct // 4)
    sys.stdout.write(f"\r  {stage:<8} [{bar}] {pct:3d}%  {done}/{total}")
    sys.stdout.flush()
    if done >= total:
        sys.stdout.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Index a PDF into the local vector store")
    parser.add_argument("pdf", help="path to the PDF file")
    parser.add_argument("--force", action="store_true", help="re-index even if already indexed")
    parser.add_argument("--size", type=int, default=None, help="chunk size in characters")
    args = parser.parse_args()

    settings = load_settings()
    if args.size:
        settings = load_settings(chunk_size=args.size)

    assistant = PdfAssistant(settings)
    path = Path(args.pdf)

    print(f"indexing: {path}")
    try:
        report = assistant.index_pdf(path, force=args.force, progress=_progress)
    except Exception as exc:
        print(f"error: {exc}")
        return 1

    if report.skipped:
        print("already indexed (use --force to rebuild)")
    else:
        print(f"chunks : {report.chunks}")
        print(f"pages  : {report.pages}")
        print(f"chars  : {report.chars}")
        print(f"time   : {report.seconds}s")
        print(f"stats  : {report.stats}")
    print(f"doc_id : {report.doc_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
