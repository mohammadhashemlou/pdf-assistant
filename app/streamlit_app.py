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

TEXTS = {
    "fa": {
        "title": "دستیار PDF",
        "caption": "چت با فایل PDF — کاملاً محلی، بدون API و بدون هزینه",
        "lang": "زبان",
        "models": "مدل‌ها",
        "host": "سرور",
        "llm": "مدل زبانی",
        "embed": "مدل embedding",
        "embed_help": "متن سند با این مدل به بردار تبدیل می‌شود. تغییرش نیاز به ایندکس مجدد دارد.",
        "topk": "تعداد قطعه‌ی بازیابی‌شده",
        "topk_help": "برای هر سؤال، این تعداد قطعه از سند پیدا و به مدل داده می‌شود. "
                     "۶ یعنی مدل فقط ۶ تکه‌ی مرتبط‌تر را می‌بیند، نه کل فایل. "
                     "کمتر = سریع‌تر و متمرکزتر، بیشتر = پوشش بیشتر ولی کندتر و پرحرف‌تر.",
        "rewrite": "بازنویسی سؤال‌های پیرو",
        "rewrite_help": "سؤال‌هایی مثل «چرا از این روش استفاده کرده؟» را قبل از جستجو "
                        "به یک سؤال مستقل تبدیل می‌کند تا جستجو درست انجام شود.",
        "doc": "سند",
        "upload": "یک PDF انتخاب کن",
        "force": "ایندکس مجدد",
        "force_help": "اگر این فایل قبلاً ایندکس شده باشد، دوباره پردازش می‌شود. "
                      "بدون این تیک، فایل تکراری فوراً باز می‌شود.",
        "index": "ایندکس کن",
        "indexed_docs": "اسناد ایندکس‌شده",
        "select_doc": "انتخاب سند",
        "clear": "پاک کردن گفتگو",
        "status_up": "Ollama وصل است",
        "status_down": "Ollama در دسترس نیست. اجرا کن: ollama serve",
        "model_missing": "مدل نصب نیست",
        "empty": "یک PDF بارگذاری کن و «ایندکس کن» را بزن. ایندکس فقط یک‌بار انجام می‌شود؛ "
                 "بعد از آن هر سؤال در چند ثانیه پاسخ داده می‌شود.",
        "sources": "منابع",
        "page": "صفحه",
        "score": "امتیاز",
        "input": "سؤالت را بنویس…",
        "thinking": "در حال استدلال…",
        "extract": "استخراج متن",
        "embedding": "ساخت بردار معنایی",
        "store": "ذخیره در دیتابیس",
        "processing": "در حال پردازش…",
        "ready": "آماده شد",
        "already": "این فایل قبلاً ایندکس شده بود.",
        "doc_id": "شناسه",
        "mismatch": "این سند با مدل embedding دیگری ایندکس شده است. برای نتیجه‌ی درست، دوباره ایندکس کن.",
        "ollama_error": "خطای Ollama",
        "unexpected": "خطای غیرمنتظره",
        "no_models": "هیچ مدلی پیدا نشد",
        "overview_note": "پاسخ بر پایه‌ی نمونه‌ای از سراسر سند ساخته شد.",
        "host_hint": "Ollama سرور اجرای مدل‌هاست؛ مدلی که پایین انتخاب می‌کنی روی همین سرور اجرا می‌شود.",
        "active_model": "مدل فعال",
        "thinking_warn": "این نسخه‌ی thinking است و بخش زیادی از پاسخ را صرف استدلال می‌کند؛ "
                         "ممکن است پاسخ خالی بدهد. نسخه‌ی instruct را انتخاب کن.",
    },
    "en": {
        "title": "PDF Assistant",
        "caption": "Chat with a PDF — fully local, no API, no cost",
        "lang": "Language",
        "models": "Models",
        "host": "Server",
        "llm": "Language model",
        "embed": "Embedding model",
        "embed_help": "Converts document text into vectors. Changing it requires re-indexing.",
        "topk": "Retrieved passages",
        "topk_help": "How many chunks are fetched per question and handed to the model. "
                     "6 means the model sees only the six most relevant passages, not the whole file. "
                     "Lower = faster and more focused, higher = broader coverage but slower and wordier.",
        "rewrite": "Rewrite follow-up questions",
        "rewrite_help": "Turns 'why did they use it?' into a standalone question before retrieval, "
                        "so follow-ups still find the right passages.",
        "doc": "Document",
        "upload": "Choose a PDF",
        "force": "Re-index",
        "force_help": "Process the file again even if it was already indexed. "
                      "Without this, a known file is opened instantly.",
        "index": "Index",
        "indexed_docs": "Indexed documents",
        "select_doc": "Select document",
        "clear": "Clear chat",
        "status_up": "Ollama connected",
        "status_down": "Ollama is not reachable. Run: ollama serve",
        "model_missing": "Model not installed",
        "empty": "Upload a PDF and press Index. Indexing happens once; after that every question "
                 "is answered in a few seconds.",
        "sources": "Sources",
        "page": "page",
        "score": "score",
        "input": "Ask something…",
        "thinking": "Thinking…",
        "extract": "Extracting text",
        "embedding": "Building vectors",
        "store": "Storing",
        "processing": "Working…",
        "ready": "Ready",
        "already": "This file was already indexed.",
        "doc_id": "id",
        "mismatch": "This document was indexed with a different embedding model. Re-index for correct results.",
        "ollama_error": "Ollama error",
        "unexpected": "Unexpected error",
        "no_models": "No models found",
        "overview_note": "Answer built from a sample of the whole document.",
        "host_hint": "Ollama is the server that runs models; the model you pick below runs on it.",
        "active_model": "Active model",
        "thinking_warn": "This is a thinking build: it spends most of the token budget on reasoning "
                         "and may return an empty answer. Pick the instruct build.",
    },
}

EMBED_HINTS = ("embed", "bge", "m3", "e5-", "gte", "minilm")


def tr(key: str) -> str:
    return TEXTS[st.session_state.lang][key]


@st.cache_resource(show_spinner=False)
def get_assistant(host: str, embed: str) -> PdfAssistant:
    """Cached per (host, embedding model) — the two things that touch the store."""

    return PdfAssistant(load_settings(ollama_host=host, embed_model=embed))


def css(lang: str) -> str:
    base = """
    @import url('https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css');
    html, body, .stApp, [data-testid="stSidebar"], input, textarea, button, select,
    h1, h2, h3, h4, h5, h6, [data-testid="stHeading"] * {
        font-family: 'Vazirmatn', 'Segoe UI', Tahoma, sans-serif !important;
    }
    .block-container { padding-top: 2rem; max-width: 1150px; }
    .src-card { border-left: 2px solid rgba(140,140,150,.45); padding: .35rem .7rem; margin: .35rem 0; }
    .src-meta { font-size: .78rem; opacity: .75; }
    .pill { display:inline-block; font-size:.72rem; padding:.1rem .45rem;
            border:1px solid rgba(140,140,150,.45); border-radius:999px; }
    /* tighter sidebar: the default spacing wastes a lot of vertical room */
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: .55rem !important; }
    [data-testid="stSidebar"] hr { margin: .35rem 0 !important; }
    [data-testid="stSidebar"] h3 { margin: .1rem 0 !important; font-size: 1.02rem !important; }
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { font-size: .84rem; }
    """
    if lang != "fa":
        return f"<style>{base}</style>"

    rtl = """
    [data-testid="stAppViewContainer"] > [data-testid="stSidebar"] {
        order: 2;
        border-right: none !important;
        border-left: 1px solid rgba(140,140,150,.25);
    }
    [data-testid="stSidebarCollapsedControl"] { left: auto !important; right: .75rem !important; }

    /* direction on the widget wrappers, not text-align: labels are flex boxes,
       so aligning text inside them does nothing */
    [data-testid="stSidebar"] [data-testid="stSlider"],
    [data-testid="stSidebar"] [data-testid="stCheckbox"],
    [data-testid="stSidebar"] [data-testid="stFileUploader"],
    [data-testid="stSidebar"] [data-testid="stRadio"],
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] { direction: rtl; }

    [data-testid="stMarkdownContainer"], [data-testid="stChatMessage"] { direction: rtl; }
    [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] h1, [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3 { unicode-bidi: plaintext; text-align: start; }
    [data-testid="stChatInput"] textarea { direction: rtl; text-align: right; }
    .src-card { border-left: none; border-right: 2px solid rgba(140,140,150,.45); }
    """
    return f"<style>{base}{rtl}</style>"


def split_models(models: list[str], embed_current: str) -> tuple[list[str], list[str]]:
    embedding = [m for m in models if any(h in m.lower() for h in EMBED_HINTS)]
    others = [m for m in models if m not in embedding]
    if embed_current not in embedding:
        embedding.insert(0, embed_current)
    return others or [embed_current], embedding


def render_sources(sources, mode: str) -> None:
    if not sources:
        return
    with st.expander(f"{tr('sources')} ({len(sources)})", expanded=False):
        if mode == "overview":
            st.caption(tr("overview_note"))
        for src in sources:
            section = f" · {src.section}" if src.section else ""
            st.markdown(
                f'<div class="src-card"><span class="pill">{tr("page")} {src.page}</span>'
                f'<span class="src-meta">{section} · {tr("score")} {src.score:.2f}</span><br>'
                f"{src.preview}…</div>",
                unsafe_allow_html=True,
            )


def init_state() -> None:
    st.session_state.setdefault("lang", "fa")
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("doc_id", None)
    st.session_state.setdefault("doc_title", None)


def sidebar(assistant: PdfAssistant, settings) -> dict:
    with st.sidebar:
        choice = st.radio(
            tr("lang"),
            options=["fa", "en"],
            format_func=lambda code: "فارسی" if code == "fa" else "English",
            index=0 if st.session_state.lang == "fa" else 1,
            horizontal=True,
        )
        if choice != st.session_state.lang:
            st.session_state.lang = choice
            st.rerun()

        st.divider()
        st.subheader(tr("models"))

        try:
            installed = assistant.client.list_models()
        except OllamaError:
            installed = []
        llm_options, embed_options = split_models(installed, settings.embed_model)

        st.caption(f"{tr('host')}: `{settings.ollama_host}`")
        st.caption(tr("host_hint"))

        llm_model = st.selectbox(
            tr("llm"),
            options=llm_options,
            index=llm_options.index(settings.llm_model) if settings.llm_model in llm_options else 0,
            help=None if installed else tr("no_models"),
        )
        if "qwen3" in llm_model.lower() and "instruct" not in llm_model.lower():
            st.warning(tr("thinking_warn"))

        embed_model = st.selectbox(
            tr("embed"),
            options=embed_options,
            index=embed_options.index(settings.embed_model) if settings.embed_model in embed_options else 0,
            help=tr("embed_help"),
        )

        top_k = st.slider(tr("topk"), 3, 12, settings.top_k, help=tr("topk_help"))
        rewrite = st.checkbox(tr("rewrite"), value=settings.rewrite_followups, help=tr("rewrite_help"))

        st.divider()
        st.subheader(tr("doc"))

        upload = st.file_uploader(tr("upload"), type=["pdf"])
        force = st.checkbox(tr("force"), value=False, help=tr("force_help"))

        if upload is not None:
            target = settings.pdf_dir / upload.name
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists() or target.stat().st_size != upload.size:
                target.write_bytes(upload.getbuffer())

            if st.button(tr("index"), type="primary", use_container_width=True):
                bar = st.progress(0.0, text=tr("processing"))
                labels = {"extract": tr("extract"), "embed": tr("embedding"), "store": tr("store")}

                def progress(stage: str, done: int, total: int) -> None:
                    ratio = (done / total) if total else 0.0
                    bar.progress(min(ratio, 1.0), text=f"{labels.get(stage, stage)} — {done}/{total}")

                try:
                    report = assistant.index_pdf(target, force=force, progress=progress)
                except PdfError as exc:
                    bar.empty()
                    st.error(str(exc))
                except OllamaError as exc:
                    bar.empty()
                    st.error(f"{tr('ollama_error')}: {exc}")
                except Exception as exc:  # pragma: no cover
                    bar.empty()
                    st.error(f"{tr('unexpected')}: {exc}")
                else:
                    bar.empty()
                    st.session_state.doc_id = report.doc_id
                    st.session_state.doc_title = report.title
                    st.session_state.messages = []
                    if report.skipped:
                        st.info(tr("already"))
                    else:
                        st.success(f"{tr('ready')}: {report.pages}p · {report.chunks} · {report.seconds}s")

        docs = assistant.registry.all()
        if docs:
            st.divider()
            st.caption(tr("indexed_docs"))
            options = {f"{r.title} ({r.pages}p)": r for r in docs}
            labels = list(options.keys())
            current = next(
                (lbl for lbl, r in options.items() if r.doc_id == st.session_state.doc_id), None
            )
            picked = st.selectbox(
                tr("select_doc"),
                labels,
                index=labels.index(current) if current in labels else 0,
                label_visibility="collapsed",
            )
            record = options[picked]
            st.session_state.doc_id = record.doc_id
            st.session_state.doc_title = record.title
            if record.embed_model and record.embed_model != settings.embed_model:
                st.warning(tr("mismatch"))

        st.divider()
        if st.button(tr("clear"), use_container_width=True):
            st.session_state.messages = []
            st.rerun()

        health = assistant.health()
        st.divider()
        if health["ollama_up"]:
            st.caption(f"{tr('status_up')} · {len(health['models'])}")
            st.caption(f"{tr('active_model')}: `{llm_model}`")
        else:
            st.error(tr("status_down"))
        for model in health["missing"]:
            st.warning(f"{tr('model_missing')}: `{model}`\n\n`ollama pull {model}`")

    return {"llm": llm_model, "embed": embed_model, "top_k": top_k, "rewrite": rewrite}


def main() -> None:
    init_state()
    st.markdown(css(st.session_state.lang), unsafe_allow_html=True)

    settings = load_settings()
    assistant = get_assistant(settings.ollama_host, settings.embed_model)

    st.title(tr("title"))
    st.caption(tr("caption"))

    controls = sidebar(assistant, settings)
    if controls["embed"] != settings.embed_model:
        assistant = get_assistant(settings.ollama_host, controls["embed"])

    if not st.session_state.doc_id:
        st.info(tr("empty"))
        st.stop()

    direction = "rtl" if st.session_state.lang == "fa" else "ltr"
    st.markdown(
        f'<div dir="{direction}" style="text-align:start;margin-bottom:.4rem">'
        f"<b>{st.session_state.doc_title}</b> · "
        f'<span class="src-meta">{tr("doc_id")}: {st.session_state.doc_id[:12]}</span></div>',
        unsafe_allow_html=True,
    )

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                render_sources(message.get("sources", []), message.get("mode", "search"))

    question = st.chat_input(tr("input"))
    if not question:
        return

    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    history = [
        {"role": m["role"], "content": m["content"]} for m in st.session_state.messages[:-1]
    ]

    with st.chat_message("assistant"):
        status = st.empty()
        placeholder = st.empty()
        answer = ""
        sources: list = []
        mode = "search"
        try:
            for event in assistant.ask(
                question,
                doc_id=st.session_state.doc_id,
                history=history,
                k=controls["top_k"],
                model=controls["llm"],
                rewrite=controls["rewrite"],
            ):
                if event["type"] == "sources":
                    sources = event["sources"]
                    mode = event.get("mode", "search")
                elif event["type"] == "thinking":
                    if not answer:
                        status.caption(tr("thinking"))
                elif event["type"] == "token":
                    if not answer:
                        status.empty()
                    answer += event["text"]
                    placeholder.markdown(answer + "▌")
        except OllamaError as exc:
            placeholder.empty()
            status.empty()
            st.error(f"{tr('ollama_error')}: {exc}")
            st.stop()

        status.empty()
        placeholder.markdown(answer or "—")
        render_sources(sources, mode)

    st.session_state.messages.append(
        {"role": "assistant", "content": answer, "sources": sources, "mode": mode}
    )


if __name__ == "__main__":
    main()
