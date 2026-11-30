"""Regenerate docs/screenshot.png and docs/screenshot-fa.png from the Next.js UI.

Run with the API on :8000 and `npm run dev` on :3000:

    .venv\\Scripts\\python.exe scripts/shots.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

SHOTS = [
    (
        "screenshot.png",
        "en",
        "light",
        "rag-paper",
        "What does the retriever do in RAG?",
    ),
    (
        "screenshot-fa.png",
        "fa",
        "light",
        "Master'sThesisFinal",
        "روش پیشنهادی این پایان‌نامه چیست؟",
    ),
]


def shoot(page, name: str, lang: str, theme: str, doc: str, question: str) -> None:
    page.goto("http://localhost:3000/", wait_until="domcontentloaded")
    page.evaluate(
        """([lang, theme]) => {
            localStorage.setItem("pa-lang", JSON.stringify(lang));
            localStorage.setItem("pa-theme", JSON.stringify(theme));
            localStorage.removeItem("pa-doc");
        }""",
        [lang, theme],
    )
    page.reload(wait_until="domcontentloaded")

    # the document list arrives after the first health poll
    page.wait_for_selector(".doc-item", timeout=20_000)
    page.click(f'.doc-item:has-text("{doc}")')
    page.wait_for_timeout(500)

    page.fill(".composer textarea", question)
    page.keyboard.press("Enter")

    # streaming is over once the send button is back
    page.wait_for_selector(".msg[data-role='assistant'] .bubble", timeout=180_000)
    page.wait_for_selector(".send-button[aria-label]", timeout=180_000)
    page.wait_for_timeout(1200)

    toggle = page.query_selector(".sources-toggle")
    if toggle:
        toggle.click()
        page.wait_for_timeout(500)

    # opening the panel scrolls to the bottom; start from the question instead
    page.evaluate("document.querySelector('.chat-scroll').scrollTop = 0")
    page.wait_for_timeout(400)

    page.screenshot(path=str(DOCS / name), full_page=False)
    print(f"wrote docs/{name}")


def main() -> int:
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for name, lang, theme, doc, question in SHOTS:
            context = browser.new_context(
                viewport={"width": 1400, "height": 1000},
                device_scale_factor=2,
            )
            page = context.new_page()
            try:
                shoot(page, name, lang, theme, doc, question)
            finally:
                context.close()
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
