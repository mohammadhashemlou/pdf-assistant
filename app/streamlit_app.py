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
        "embed": "مدل Embedding",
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
        "status_up": "اتصال به Ollama برقرار است",
        "models_n": "{n} مدل",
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
        "mismatch": "این سند با مدل امبدینگ دیگری ایندکس شده است. برای نتیجه‌ی درست، دوباره ایندکس کن.",
        "ollama_error": "خطای Ollama",
        "unexpected": "خطای غیرمنتظره",
        "no_models": "هیچ مدلی پیدا نشد",
        "overview_note": "پاسخ بر پایه‌ی نمونه‌ای از سراسر سند ساخته شد.",
        "host_hint": "Ollama سروری است که مدل‌ها را اجرا می‌کند؛ مدلی که در ادامه برمی‌گزینید، "
                     "بر همین سرور به کار گرفته می‌شود.",
        "dark": "حالت تاریک",
        "active_model": "مدل فعال",
        "thinking_warn": "این نسخه‌ی thinking است و بخش زیادی از پاسخ را صرف استدلال می‌کند؛ "
                         "ممکن است پاسخ خالی بدهد. نسخه‌ی instruct را انتخاب کن.",
        "suggestion": "می‌توانی از این‌ها شروع کنی",
        "summary": "{pages} صفحه · {chunks} قطعه · {seconds} ثانیه",
        "doc_label": "{title} · {pages} صفحه",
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
        "status_up": "Connected to Ollama",
        "models_n": "{n} models",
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
        "dark": "Dark mode",
        "active_model": "Active model",
        "thinking_warn": "This is a thinking build: it spends most of the token budget on reasoning "
                         "and may return an empty answer. Pick the instruct build.",
        "suggestion": "Try one of these",
        "summary": "{pages}p · {chunks} chunks · {seconds}s",
        "doc_label": "{title} ({pages}p)",
    },
}

EMBED_HINTS = ("embed", "bge", "m3", "e5-", "gte", "minilm")

SUGGESTIONS = {
    "fa": [
        "موضوع اصلی این سند چیه؟",
        "چه روش‌هایی معرفی شده؟",
        "نتیجه‌گیری نهایی چیه؟",
    ],
    "en": [
        "What is this document about?",
        "Which methods are introduced?",
        "What is the main conclusion?",
    ],
}

_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

# the retrieval depth slider; the Persian UI renders the same numbers in Persian
TOPK_CHOICES = list(range(3, 13))


def num(value) -> str:
    """Persian digits in the Persian UI; Latin digits everywhere else."""

    text = str(value)
    return text.translate(_FA_DIGITS) if st.session_state.lang == "fa" else text

# Vazir is bundled in app/static and wired up in .streamlit/config.toml, so the
# Persian text renders the same with no internet connection. The rest of the
# stack is a fallback for machines that do not have it.
FONT = "'Vazir', 'Vazirmatn', 'IRANSansX', 'IRAN Sans', 'Dana', Tahoma, 'Segoe UI', sans-serif"


def tr(key: str) -> str:
    return TEXTS[st.session_state.lang][key]


@st.cache_resource(show_spinner=False)
def get_assistant(host: str, embed: str) -> PdfAssistant:
    """Cached per (host, embedding model) — the two things that touch the store."""

    return PdfAssistant(load_settings(ollama_host=host, embed_model=embed))


def css(lang: str) -> str:
    base = f"""
    <style>
    /* Vazir ships inside app/static and Streamlit serves it from /app/static,
       so the Persian UI renders the same with no internet connection.
       .streamlit/config.toml registers the same family for the app shell, but
       that file is only read from the directory Streamlit was started in;
       declaring the faces here too keeps the font alive when it is not. */
    @font-face {{
        font-family: 'Vazir';
        src: url('/app/static/Vazir-Regular.ttf') format('truetype');
        font-weight: 400; font-style: normal; font-display: swap;
    }}
    @font-face {{
        font-family: 'Vazir';
        src: url('/app/static/Vazir-Medium.ttf') format('truetype');
        font-weight: 500; font-style: normal; font-display: swap;
    }}
    @font-face {{
        font-family: 'Vazir';
        src: url('/app/static/Vazir-Bold.ttf') format('truetype');
        font-weight: 700; font-style: normal; font-display: swap;
    }}
    /* One font stack for every text node.
       Icons are excluded on purpose: Material Symbols draws its glyphs from the
       ligature name ("keyboard_double_arrow_left"), so overriding its family
       prints that name as visible text. The :not() chain must stay on one line:
       a line break turns it into a descendant combinator and the exclusion
       silently stops working. */
    html, body, .stApp,
    .stApp *:not([data-testid="stIconMaterial"]):not(.material-symbols-rounded):not(code):not(pre):not(kbd):not(samp) {{
        font-family: {FONT} !important;
    }}
    .stApp code, .stApp pre, .stApp kbd, .stApp samp {{
        font-family: ui-monospace, 'Cascadia Mono', Consolas, monospace !important;
    }}
    .block-container {{ padding-top: 1.6rem; max-width: 1150px; }}
    .src-card {{ border-left: 2px solid rgba(140,140,150,.45); padding: .35rem .7rem; margin: .35rem 0; }}
    .src-meta {{ font-size: .78rem; opacity: .75; }}
    .pill {{ display:inline-block; font-size:.72rem; padding:.1rem .45rem;
            border:1px solid rgba(140,140,150,.45); border-radius:999px; }}
    /* tighter sidebar: the default spacing wastes a lot of vertical room */
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{ gap: .25rem !important; }}
    [data-testid="stSidebar"] [data-testid="stElementContainer"] {{ margin-bottom: 0 !important; }}
    [data-testid="stSidebar"] hr {{ margin: .15rem 0 !important; }}
    [data-testid="stSidebar"] h3 {{ margin: .05rem 0 !important; font-size: 1rem !important; }}
    /* The status block is the last thing in the sidebar. Pinning it to the bottom
       turns the leftover height into a deliberate footer instead of a hole that
       looks like the menu failed to finish drawing. The height is capped at the
       viewport minus the 76px header so "the bottom" is the visible bottom. */
    [data-testid="stSidebarUserContent"] {{
        height: calc(100vh - 4.75rem);
        overflow-y: auto;
        padding-top: 0 !important; padding-bottom: .3rem !important;
    }}
    [data-testid="stSidebarUserContent"] > div {{
        display: flex; flex-direction: column; min-height: 100%;
    }}
    [data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] {{
        flex: 1 1 auto;
    }}
    [data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"]
        > [data-testid="stElementContainer"]:last-child {{
        margin-top: auto !important; margin-bottom: 0 !important;
    }}
    /* the uploader box is the tallest control in the menu; it does not need to be */
    [data-testid="stFileUploaderDropzone"] {{ min-height: 4.2rem; padding: .35rem .6rem; }}
    [data-testid="stSidebar"] [data-testid="stFileUploader"] section {{ min-height: 0; }}
    /* Labels at 400 looked thinner than the headings above them, which reads as
       "the font did not apply". Medium weight and a slightly larger size make
       the sidebar one consistent typeface. */
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] label,
    [data-testid="stSidebar"] [data-testid="stRadio"] p {{
        font-size: .9rem !important; font-weight: 500 !important;
    }}
    [data-testid="stSidebar"] button p {{ font-weight: 500 !important; }}
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{ font-size: .76rem; }}
    </style>
    """
    if lang != "fa":
        return base

    rtl = """
    <style>
    /* ---- the sidebar lives on the right ---- */
    [data-testid="stAppViewContainer"] > [data-testid="stSidebar"] {
        order: 2;
        border-right: none !important;
        border-left: 1px solid rgba(140,140,150,.25);
    }
    /* Collapsed, Streamlit animates the panel down to zero width. The panel
       already travels towards the right edge (it is order:2), but its contents
       re-lay-out as the box narrows: every label wraps into a vertical column
       of letters that paints over the page for the length of the animation.
       Keeping the inner content at its natural width stops the reflow, so the
       panel closes like a curtain instead, and the fade hides the clipped edge. */
    [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        min-width: 19rem !important;
    }
    [data-testid="stSidebar"][data-collapsed="true"] {
        overflow: hidden !important;
        pointer-events: none !important;
        border-left: none !important;
    }
    [data-testid="stSidebar"][data-collapsed="true"] [data-testid="stSidebarContent"] {
        opacity: 0;
    }
    /* The reopen button is rendered in the header, which is still LTR. It sits
       just left of the app menu button so the two do not cover each other. */
    [data-testid="stExpandSidebarButton"] {
        position: fixed !important;
        top: 10px !important;
        right: 3.4rem !important;
        left: auto !important;
        z-index: 1000000 !important;
    }
    /* The chevrons are drawn for a left-hand sidebar: "«" collapses towards the
       left. Here the panel leaves towards the right, so both icons are mirrored
       or they point at the wrong edge. They are Material Symbols ligatures, not
       SVGs, so the transform goes on the glyph span and it has to become a box
       first — transforms are ignored on inline elements. */
    [data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"],
    [data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] {
        display: inline-block !important;
        transform: scaleX(-1) !important;
    }
    /* With direction:rtl on the sidebar the header row already starts at the
       right, so the collapse chevron lands on the inner edge by itself. */
    [data-testid="stSidebarHeader"] { direction: rtl; }

    /* the retrieval slider prints its own value in Persian, so the min/max tick
       labels are redundant — and in a 244px column they collide with the row
       below and get clipped at the sidebar edge */
    [data-testid="stSliderTickBar"] {
        display: none !important;
    }

    /* ---- direction on containers, not text-align: labels are flex boxes,
           so aligning text inside them does nothing ---- */
    [data-testid="stSidebar"], main.stMain, [data-testid="stMainBlockContainer"] { direction: rtl; }
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] { direction: rtl; }
    [data-testid="stCaptionContainer"], [data-testid="stAlert"],
    [data-testid="stExpander"], [data-testid="stProgress"] { direction: rtl; text-align: right; }
    /* model names and the server URL are Latin: keep them reading left to right */
    [data-testid="stSelectbox"] { direction: ltr; }
    [data-testid="stSelectbox"] [data-testid="stWidgetLabel"] { direction: rtl; }
    /* the first starter question should sit on the right, like the rest */
    [data-testid="stHorizontalBlock"] { direction: rtl; }

    [data-testid="stMarkdownContainer"], [data-testid="stChatMessage"] { direction: rtl; }
    [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] h1, [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3 { unicode-bidi: plaintext; text-align: start; }
    [data-testid="stChatInput"] textarea { direction: rtl; text-align: right; }
    .src-card { border-left: none; border-right: 2px solid rgba(140,140,150,.45); }
    /* Streamlit's own deploy menu is English-only chrome; this app is local */
    [data-testid="stAppDeployButton"] { display: none !important; }

    /* ---- the ⋮ menu has no locale switch either. Same trick as the uploader:
           the English label is hidden and the Persian one is printed from CSS.
           The screen-recording entry is a debugging tool, not a feature of this
           app, so it is removed rather than translated. ---- */
    [data-testid="stMainMenuList"] { direction: rtl; }
    [data-testid="stMainMenuItemLabel"] { font-size: 0 !important; }
    [data-testid="stMainMenuItemLabel"]::after { font-size: .85rem; }
    [data-testid="stMainMenuItem-rerun"] [data-testid="stMainMenuItemLabel"]::after {
        content: "اجرای مجدد";
    }
    [data-testid="stMainMenuItem-clearCache"] [data-testid="stMainMenuItemLabel"]::after {
        content: "پاک کردن حافظه";
    }
    [data-testid="stMainMenuItem-print"] [data-testid="stMainMenuItemLabel"]::after {
        content: "چاپ";
    }
    [data-testid="stMainMenuItem-recordScreencast"] { display: none !important; }
    /* this one carries its label as a bare text node, so the whole button is
       collapsed and the label is re-drawn before the toggle */
    [data-testid="stMainMenuItem-autoRerun"] { font-size: 0 !important; }
    [data-testid="stMainMenuItem-autoRerun"]::after {
        content: "اجرای خودکار"; font-size: .85rem; order: -1;
    }
    /* the footer is "Made with Streamlit v1.67.0" plus a copy button */
    [data-testid="stMainMenuPopover"] div:has(> .stMenuVersionCopyButton) > span {
        font-size: 0 !important;
    }
    [data-testid="stMainMenuPopover"] div:has(> .stMenuVersionCopyButton) > span::after {
        content: "ساخته‌شده با Streamlit"; font-size: .7rem;
    }
    [data-testid="stMainMenuPopover"] .stMenuVersionCopyButton { display: none !important; }

    /* Streamlit hard-codes two English strings in the uploader; there is no
       locale switch, so they are replaced here. The original text is hidden
       rather than shrunk: its <p> carries its own font-size. */
    [data-testid="stFileUploaderDropzone"] button [data-testid="stMarkdownContainer"] {
        display: none !important;
    }
    [data-testid="stFileUploaderDropzone"] button::after {
        content: "انتخاب فایل"; font-size: .85rem;
    }
    [data-testid="stFileUploaderDropzoneInstructions"] span { font-size: 0 !important; }
    [data-testid="stFileUploaderDropzoneInstructions"] span::after {
        content: "حداکثر ۲۰۰ مگابایت · فقط PDF"; font-size: .72rem;
    }
    </style>
    """
    return base + rtl


def split_models(models: list[str], embed_current: str) -> tuple[list[str], list[str]]:
    embedding = [m for m in models if any(h in m.lower() for h in EMBED_HINTS)]
    others = [m for m in models if m not in embedding]
    if embed_current not in embedding:
        embedding.insert(0, embed_current)
    return others or [embed_current], embedding


def render_sources(sources, mode: str) -> None:
    if not sources:
        return
    with st.expander(f"{tr('sources')} ({num(len(sources))})", expanded=False):
        if mode == "overview":
            st.caption(tr("overview_note"))
        for src in sources:
            section = f" · {src.section}" if src.section else ""
            st.markdown(
                f'<div class="src-card"><span class="pill">{tr("page")} {src.page}</span>'
                f'<span class="src-meta">{section} · {tr("score")} {num(f"{src.score:.2f}")}</span><br>'
                f"{src.preview}…</div>",
                unsafe_allow_html=True,
            )


def topk_control(default: int) -> int:
    """Retrieval depth.

    A plain st.slider always prints Latin digits — its number comes from a
    printf format string, which cannot be translated. The Persian UI therefore
    uses a select slider whose options are Persian numerals, and the chosen
    option is mapped back to an int.
    """

    if st.session_state.lang != "fa":
        return st.slider(
            tr("topk"), TOPK_CHOICES[0], TOPK_CHOICES[-1], default, help=tr("topk_help")
        )

    labels = [num(value) for value in TOPK_CHOICES]
    start = labels[TOPK_CHOICES.index(default)] if default in TOPK_CHOICES else labels[0]
    picked = st.select_slider(tr("topk"), options=labels, value=start, help=tr("topk_help"))
    return TOPK_CHOICES[labels.index(picked)]


def theme_base() -> str:
    """The palette the server is currently rendering with.

    st._config is private, so every access is guarded: on a Streamlit build where
    the option moved, the app should fall back to light instead of crashing.
    """

    try:
        return st._config.get_option("theme.base") or "light"
    except Exception:  # pragma: no cover - private API
        return "light"


def set_theme(dark: bool) -> None:
    try:
        st._config.set_option("theme.base", "dark" if dark else "light")
    except Exception:  # pragma: no cover - private API
        pass


def init_state() -> None:
    st.session_state.setdefault("lang", "fa")
    # The palette lives in the server config, so a fresh session adopts whatever
    # the previous one left behind instead of snapping back to light.
    st.session_state.setdefault("dark", theme_base() == "dark")
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("doc_id", None)
    st.session_state.setdefault("doc_title", None)
    st.session_state.setdefault("pending", None)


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

        dark = st.toggle(tr("dark"), value=st.session_state.dark)
        if dark != st.session_state.dark:
            st.session_state.dark = dark
            # There is no public runtime theme switch; theme.base is the option
            # the frontend reads, and the rerun pushes the new palette out.
            set_theme(dark)
            st.rerun()

        st.divider()
        st.subheader(tr("models"))

        try:
            installed = assistant.client.list_models()
        except OllamaError:
            installed = []
        llm_options, embed_options = split_models(installed, settings.embed_model)

        st.caption(f"{tr('host')}: {settings.ollama_host}")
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

        top_k = topk_control(settings.top_k)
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
                    bar.progress(
                        min(ratio, 1.0),
                        text=f"{labels.get(stage, stage)} — {num(done)}/{num(total)}",
                    )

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
                        st.success(
                            f"{tr('ready')}: "
                            + tr("summary").format(
                                pages=num(report.pages),
                                chunks=num(report.chunks),
                                seconds=num(report.seconds),
                            )
                        )

        docs = assistant.registry.all()
        if docs:
            st.divider()
            st.caption(tr("indexed_docs"))
            options = {tr("doc_label").format(title=r.title, pages=num(r.pages)): r for r in docs}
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
        # one caption, not two: the CSS pins the last element of the sidebar to
        # the bottom, and that only works if the footer is a single element
        if health["ollama_up"]:
            st.caption(
                f"{tr('status_up')} · {tr('models_n').format(n=num(len(health['models'])))}  \n"
                f"{tr('active_model')}: {llm_model}"
            )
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

    pending = st.session_state.pop("pending", None)
    # The input is rendered first so this run knows whether the user just asked
    # something: otherwise the starter buttons stay on screen next to the very
    # question they were replaced by. It is pinned to the bottom either way.
    typed = st.chat_input(tr("input"))
    question = pending or typed

    if not st.session_state.messages and not question:
        st.caption(tr("suggestion"))
        columns = st.columns(len(SUGGESTIONS[st.session_state.lang]))
        for column, sample in zip(columns, SUGGESTIONS[st.session_state.lang]):
            if column.button(sample, use_container_width=True, key=f"sample-{sample}"):
                st.session_state.pending = sample
                st.rerun()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                render_sources(message.get("sources", []), message.get("mode", "search"))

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
