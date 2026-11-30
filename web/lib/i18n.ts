import type { Lang } from "./types";

/**
 * All copy lives here. The Persian column is the default; English mirrors it.
 * Keeping both in one object makes a missing translation a type error instead
 * of an English sentence leaking into the Persian UI.
 */
export const STRINGS = {
  fa: {
    dir: "rtl" as const,
    title: "دستیار PDF",
    tagline: "چت با فایل PDF — کاملاً محلی، بدون API و بدون هزینه",
    language: "زبان",
    darkMode: "حالت تاریک",
    models: "مدل‌ها",
    server: "سرور",
    hostHint: "Ollama سروری است که مدل‌ها را اجرا می‌کند؛ مدل انتخابی بر همین سرور اجرا می‌شود.",
    llm: "مدل زبانی",
    embed: "مدل Embedding",
    embedHint: "تغییر این مدل نیازمند نمایه‌سازی دوباره است.",
    topk: "تعداد قطعه‌ی بازیابی‌شده",
    topkHint:
      "برای هر سؤال، این تعداد قطعه از سند پیدا و به مدل داده می‌شود. کمتر = سریع‌تر و متمرکزتر، بیشتر = پوشش بیشتر ولی کندتر.",
    thinkingHint: "این نسخه‌ی thinking است و ممکن است پاسخ خالی بدهد؛ نسخه‌ی instruct را انتخاب کن.",
    rewrite: "بازنویسی سؤال‌های پیرو",
    rewriteHint: "سؤال‌هایی مثل «چرا از این روش استفاده کرده؟» را به سؤال مستقل تبدیل می‌کند.",
    document: "سند",
    upload: "انتخاب فایل",
    drop: "فایل PDF را اینجا رها کن یا کلیک کن",
    index: "نمایه کن",
    reindex: "نمایه‌سازی مجدد",
    indexHint:
      "نمایه‌سازی متن سند را یک‌بار به قطعه‌های کوچک تقسیم می‌کند تا از آن پس هر سؤال در چند ثانیه پاسخ بگیرد. برای هر فایل فقط یک‌بار لازم است.",
    documents: "اسناد نمایه‌شده",
    noDocs: "هنوز سندی نمایه نشده است",
    clear: "پاک کردن گفتگو",
    sources: "منابع",
    page: "صفحه",
    score: "امتیاز",
    placeholder: "سؤالت را بنویس…",
    send: "ارسال",
    thinking: "در حال استدلال…",
    connected: "متصل به Ollama",
    disconnected: "Ollama در دسترس نیست — ollama serve را اجرا کن",
    activeModel: "مدل فعال",
    deleteDoc: "حذف این سند",
    indexing: "در حال نمایه‌سازی…",
    stageExtract: "استخراج متن",
    stageEmbed: "ساخت بردار معنایی",
    stageStore: "ذخیره در دیتابیس",
    ready: "آماده شد",
    already: "این فایل قبلاً نمایه شده بود.",
    mismatch: "این سند با مدل Embedding دیگری نمایه شده است.",
    suggestions: ["موضوع اصلی این سند چیه؟", "چه روش‌هایی معرفی شده؟", "نتیجه‌گیری نهایی چیه؟"],
    emptyTitle: "یک PDF را نمایه کن تا گفتگو شروع شود",
    emptyBody:
      "نمایه‌سازی فقط یک‌بار انجام می‌شود؛ بعد از آن هر سؤال در چند ثانیه پاسخ داده می‌شود و هر پاسخ صفحه‌ی منبع را نشان می‌دهد.",
    toggleSidebar: "باز و بسته کردن منو",
    copy: "کپی",
    copied: "کپی شد",
    error: "خطا",
    retry: "تلاش دوباره",
    stopped: "پاسخ متوقف شد",
    overviewNote: "پاسخ بر پایه‌ی نمونه‌ای از سراسر سند ساخته شد.",
  },
  en: {
    dir: "ltr" as const,
    title: "PDF Assistant",
    tagline: "Chat with a PDF — fully local, no API, no cost",
    language: "Language",
    darkMode: "Dark mode",
    models: "Models",
    server: "Server",
    hostHint: "Ollama is the server that runs models; the model you pick runs on it.",
    llm: "Language model",
    embed: "Embedding model",
    embedHint: "Changing it requires re-indexing.",
    topk: "Retrieved passages",
    topkHint:
      "How many chunks are fetched per question. Lower = faster and more focused, higher = broader but slower.",
    thinkingHint: "Thinking build — it may return an empty answer. Pick the instruct build.",
    rewrite: "Rewrite follow-up questions",
    rewriteHint: "Turns 'why did they use it?' into a standalone question before retrieval.",
    document: "Document",
    upload: "Choose a file",
    drop: "Drop a PDF here or click to browse",
    index: "Index",
    reindex: "Re-index",
    indexHint:
      "Indexing splits the document into small passages once, so every later question is answered in seconds. Once per file is enough.",
    documents: "Indexed documents",
    noDocs: "No document indexed yet",
    clear: "Clear chat",
    sources: "Sources",
    page: "page",
    score: "score",
    placeholder: "Ask something…",
    send: "Send",
    thinking: "Thinking…",
    connected: "Connected to Ollama",
    disconnected: "Ollama is not reachable — run: ollama serve",
    activeModel: "Active model",
    deleteDoc: "Delete this document",
    indexing: "Indexing…",
    stageExtract: "Extracting text",
    stageEmbed: "Building vectors",
    stageStore: "Storing",
    ready: "Ready",
    already: "This file was already indexed.",
    mismatch: "This document was indexed with a different embedding model.",
    suggestions: ["What is this document about?", "Which methods are introduced?", "What is the conclusion?"],
    emptyTitle: "Index a PDF to start the conversation",
    emptyBody:
      "Indexing happens once; after that every question is answered in seconds and every answer shows the page it came from.",
    toggleSidebar: "Toggle menu",
    copy: "Copy",
    copied: "Copied",
    error: "Error",
    retry: "Retry",
    stopped: "Stopped",
    overviewNote: "Answer built from a sample of the whole document.",
  },
} as const;

export type Copy = (typeof STRINGS)[Lang];

export function t(lang: Lang): Copy {
  return STRINGS[lang];
}

const FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹";

/** Persian numerals for the Persian UI; Latin everywhere else. */
export function num(value: number | string, lang: Lang): string {
  const text = String(value);
  if (lang !== "fa") return text;
  return text
    .replace(/[0-9]/g, (d) => FA_DIGITS[Number(d)])
    .replace(/\.(?=[۰-۹])/g, "٫");
}
