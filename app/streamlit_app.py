"""Streamlit UI: upload a PDF, index it, then chat with citations.

Run:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from rag.config import load_settings  # noqa: E402
from rag.extract import PdfError  # noqa: E402
from rag.ollama import OllamaError  # noqa: E402
from rag.pipeline import PdfAssistant  # noqa: E402

st.set_page_config(page_title="PDF Assistant", layout="wide")

st.markdown(
    """
    <style>
      .block-container { padding-top: 2.2rem; max-width: 1150px; }
      .src-card { border-left: 2px solid rgba(140,140,150,.45); padding: .35rem .7rem; margin: .35rem 0; }
      .src-meta { font-size: .78rem; opacity: .75; }
      .pill { display:inline-block; font-size:.72rem; padding:.1rem .45rem; border:1px solid rgba(140,140,150,.45); border-radius:999px; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner=False)
def get_assistant(host: str, llm: str, embed: str, k: int, rewrite: bool) -> PdfAssistant:
    settings = load_settings(
        ollama_host=host,
        llm_model=llm,
        embed_model=embed,
        top_k=k,
        rewrite_followups=rewrite,
    )
    return PdfAssistant(settings)


def init_state() -> None:
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("doc_id", None)
    st.session_state.setdefault("doc_title", None)


def render_sources(sources) -> None:
    if not sources:
        return
    with st.expander(f"منابع ({len(sources)})", expanded=False):
        for src in sources:
            section = f" · {src.section}" if src.section else ""
            st.markdown(
                f'<div class="src-card"><span class="pill">صفحه {src.page}</span>'
                f'<span class="src-meta">{section} · امتیاز {src.score:.2f}</span><br>'
                f"{src.preview}…</div>",
                unsafe_allow_html=True,
            )


def sidebar(assistant: PdfAssistant) -> None:
    with st.sidebar:
        st.subheader("مدل‌ها")

        defaults = assistant.settings
        host = st.text_input("Ollama host", value=defaults.ollama_host)
        llm = st.text_input("مدل زبانی", value=defaults.llm_model)
        embed = st.text_input("مدل embedding", value=defaults.embed_model)
        k = st.slider("تعداد قطعه بازیابی‌شده", 3, 12, defaults.top_k)
        rewrite = st.checkbox("بازنویسی سؤال‌های پیرو", value=defaults.rewrite_followups)

        st.divider()
        st.subheader("سند")

        upload = st.file_uploader("یک PDF انتخاب کن", type=["pdf"])
        force = st.checkbox("ایندکس مجدد حتی اگر قبلاً انجام شده", value=False)

        if upload is not None:
            target = defaults.pdf_dir / upload.name
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists() or target.stat().st_size != upload.size:
                target.write_bytes(upload.getbuffer())

            if st.button("ایندکس کن", type="primary", use_container_width=True):
                bar = st.progress(0.0, text="در حال پردازش…")

                def progress(stage: str, done: int, total: int) -> None:
                    ratio = (done / total) if total else 0.0
                    labels = {
                        "extract": "استخراج متن",
                        "embed": "ساخت بردار معنایی",
                        "store": "ذخیره در دیتابیس",
                    }
                    bar.progress(min(ratio, 1.0), text=f"{labels.get(stage, stage)} — {done}/{total}")

                try:
                    report = assistant.index_pdf(target, force=force, progress=progress)
                except PdfError as exc:
                    bar.empty()
                    st.error(str(exc))
                except OllamaError as exc:
                    bar.empty()
                    st.error(f"خطای Ollama: {exc}")
                except Exception as exc:  # pragma: no cover - unexpected
                    bar.empty()
                    st.error(f"خطای غیرمنتظره: {exc}")
                else:
                    bar.empty()
                    st.session_state.doc_id = report.doc_id
                    st.session_state.doc_title = report.title
                    st.session_state.messages = []
                    if report.skipped:
                        st.info("این فایل قبلاً ایندکس شده بود.")
                    else:
                        st.success(
                            f"آماده شد: {report.pages} صفحه، {report.chunks} قطعه، {report.seconds}s"
                        )

        docs = assistant.registry.all()
        if docs:
            st.divider()
            st.caption("اسناد ایندکس‌شده")
            options = {f"{r.title} ({r.pages}p)": r for r in docs}
            current = next(
                (label for label, r in options.items() if r.doc_id == st.session_state.doc_id),
                None,
            )
            labels = list(options.keys())
            choice = st.selectbox(
                "انتخاب سند",
                labels,
                index=labels.index(current) if current in labels else 0,
                label_visibility="collapsed",
            )
            if choice:
                record = options[choice]
                st.session_state.doc_id = record.doc_id
                st.session_state.doc_title = record.title

        st.divider()
        if st.button("پاک کردن گفتگو", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

        health = assistant.health()
        st.divider()
        if health["ollama_up"]:
            st.caption(f"Ollama وصل است · {len(health['models'])} مدل")
        else:
            st.error("Ollama در دسترس نیست. در cmd اجرا کن: ollama serve")
        if health["missing"]:
            for model in health["missing"]:
                st.warning(f"مدل نصب نیست: `{model}`\n\n`ollama pull {model}`")


def main() -> None:
    init_state()

    st.title("PDF Assistant")
    st.caption("چت با فایل PDF — کاملاً محلی، بدون API و بدون هزینه")

    defaults = load_settings()
    assistant = get_assistant(
        defaults.ollama_host,
        defaults.llm_model,
        defaults.embed_model,
        defaults.top_k,
        defaults.rewrite_followups,
    )

    sidebar(assistant)

    if not st.session_state.doc_id:
        st.info(
            "برای شروع، یک PDF در نوار کنار بارگذاری کن و «ایندکس کن» را بزن. "
            "ایندکس فقط یک‌بار انجام می‌شود؛ بعد از آن هر سؤال در چند ثانیه پاسخ داده می‌شود."
        )
        st.stop()

    st.markdown(
        f"**{st.session_state.doc_title}** · "
        f'<span class="src-meta">doc_id: {st.session_state.doc_id[:12]}</span>',
        unsafe_allow_html=True,
    )

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                render_sources(message.get("sources", []))

    question = st.chat_input("سؤالت را بنویس…")
    if not question:
        return

    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    history = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.messages[:-1]
    ]

    with st.chat_message("assistant"):
        status = st.empty()
        placeholder = st.empty()
        answer = ""
        sources = []
        try:
            for event in assistant.ask(
                question,
                doc_id=st.session_state.doc_id,
                history=history,
            ):
                if event["type"] == "sources":
                    sources = event["sources"]
                elif event["type"] == "thinking":
                    if not answer:
                        status.caption("در حال استدلال…")
                elif event["type"] == "token":
                    if not answer:
                        status.empty()
                    answer += event["text"]
                    placeholder.markdown(answer + "▌")
        except OllamaError as exc:
            placeholder.empty()
            status.empty()
            st.error(f"خطای Ollama: {exc}")
            st.stop()

        status.empty()
        placeholder.markdown(answer or "—")
        render_sources(sources)

    st.session_state.messages.append(
        {"role": "assistant", "content": answer, "sources": sources}
    )


if __name__ == "__main__":
    main()
