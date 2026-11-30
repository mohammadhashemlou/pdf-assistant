"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { ask, deleteDocument, fetchDocuments, fetchHealth, indexDocument } from "@/lib/api";
import { num, t } from "@/lib/i18n";
import { splitModels } from "@/lib/models";
import type { DocRecord, Health, Lang, Message, Theme } from "@/lib/types";
import Chat from "./Chat";
import Sidebar, { type Indexing } from "./Sidebar";

const KEYS = {
  lang: "pa-lang",
  theme: "pa-theme",
  doc: "pa-doc",
  llm: "pa-llm",
  embed: "pa-embed",
  k: "pa-k",
  rewrite: "pa-rewrite",
  sidebar: "pa-sidebar",
};

function uid(): string {
  return Math.random().toString(36).slice(2, 10);
}

/** State that survives a reload. The boot script in layout.tsx reads the same keys. */
function useStored<T>(key: string, initial: T): [T, (value: T) => void] {
  const [value, setValue] = useState<T>(initial);

  useEffect(() => {
    const raw = window.localStorage.getItem(key);
    if (raw === null) return;
    try {
      setValue(JSON.parse(raw) as T);
    } catch {
      /* ignore a corrupted entry */
    }
  }, [key]);

  const set = useCallback(
    (next: T) => {
      setValue(next);
      try {
        window.localStorage.setItem(key, JSON.stringify(next));
      } catch {
        /* private mode */
      }
    },
    [key],
  );

  return [value, set];
}

export default function AppShell() {
  const [lang, setLang] = useStored<Lang>(KEYS.lang, "fa");
  const [theme, setTheme] = useStored<Theme>(KEYS.theme, "light");
  const [docId, setDocId] = useStored<string | null>(KEYS.doc, null);
  const [llm, setLlm] = useStored<string>(KEYS.llm, "");
  const [embed, setEmbed] = useStored<string>(KEYS.embed, "bge-m3");
  const [topK, setTopK] = useStored<number>(KEYS.k, 6);
  const [rewrite, setRewrite] = useStored<boolean>(KEYS.rewrite, true);
  const [sidebarOpen, setSidebarOpen] = useStored<boolean>(KEYS.sidebar, true);

  const [health, setHealth] = useState<Health | null>(null);
  const [docs, setDocs] = useState<DocRecord[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [busy, setBusy] = useState(false);
  const [indexing, setIndexing] = useState<Indexing>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [isMobile, setIsMobile] = useState(false);

  const abort = useRef<AbortController | null>(null);
  const copy = t(lang);

  // The <html> element is the single source of truth for direction and palette.
  useEffect(() => {
    const root = document.documentElement;
    root.lang = lang;
    root.dir = lang === "fa" ? "rtl" : "ltr";
    root.dataset.theme = theme;
  }, [lang, theme]);

  // Keep the tab title in the active language. React never renders a <title>
  // here (see layout.tsx), so nothing overwrites this assignment.
  useEffect(() => {
    document.title = `${copy.title} — ${copy.tagline.split(" — ")[0]}`;
  }, [copy.title, copy.tagline]);

  // One flag drives both the desktop column and the mobile drawer. On a first
  // visit the drawer starts closed, since on a phone it covers the whole screen.
  useEffect(() => {
    const mq = window.matchMedia("(max-width: 900px)");
    const apply = () => {
      setIsMobile(mq.matches);
      if (mq.matches && window.localStorage.getItem(KEYS.sidebar) === null) {
        setSidebarOpen(false);
      }
    };
    apply();
    mq.addEventListener("change", apply);
    return () => mq.removeEventListener("change", apply);
  }, [setSidebarOpen]);

  const toggleSidebar = useCallback(() => {
    setSidebarOpen(!sidebarOpen);
  }, [sidebarOpen, setSidebarOpen]);

  const refresh = useCallback(async () => {
    try {
      const [nextHealth, nextDocs] = await Promise.all([fetchHealth(), fetchDocuments()]);
      setHealth(nextHealth);
      setDocs(nextDocs);
      return nextDocs;
    } catch {
      setHealth(null);
      return [];
    }
  }, []);

  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => void refresh(), 30_000);
    return () => window.clearInterval(timer);
  }, [refresh]);

  // Adopt the server's configured models, and repair a stored value that is no
  // longer usable — a stale name left in localStorage by an older build used to
  // be sent to Ollama as-is, which fails every question with a bare 400.
  useEffect(() => {
    if (!health) return;
    const options = splitModels(health.models, health.embed_model);
    const chatModels = options.llm.filter((m) => m !== health.embed_model);
    const fallbackLlm = chatModels.includes(health.llm_model)
      ? health.llm_model
      : (chatModels[0] ?? "");

    if (!llm || !chatModels.includes(llm)) {
      if (fallbackLlm) setLlm(fallbackLlm);
    }
    if (!embed || !options.embed.includes(embed)) {
      setEmbed(health.embed_model);
    }
  }, [health, llm, embed, setLlm, setEmbed]);

  // Pick a document on first load, and re-pick if the stored one was deleted
  // from another tab or the CLI.
  useEffect(() => {
    if (!docs.length) return;
    if (!docId || !docs.some((doc) => doc.doc_id === docId)) {
      setDocId(docs[0].doc_id);
    }
  }, [docs, docId, setDocId]);

  const patch = useCallback((id: string, changes: Partial<Message>) => {
    setMessages((current) =>
      current.map((message) => (message.id === id ? { ...message, ...changes } : message)),
    );
  }, []);

  const send = useCallback(
    async (text: string) => {
      if (busy || !docId) return;

      const history = messages
        .slice(-8)
        .map((message) => ({ role: message.role, content: message.content }));
      const answerId = uid();

      setMessages((current) => [
        ...current,
        { id: uid(), role: "user", content: text },
        { id: answerId, role: "assistant", content: "", sources: [], streaming: true },
      ]);
      setBusy(true);

      const controller = new AbortController();
      abort.current = controller;

      try {
        for await (const event of ask(
          { question: text, doc_id: docId, history, k: topK, model: llm || null, rewrite },
          controller.signal,
        )) {
          if (event.type === "sources") {
            patch(answerId, { sources: event.sources, mode: event.mode });
          } else if (event.type === "token") {
            setMessages((current) =>
              current.map((message) =>
                message.id === answerId
                  ? { ...message, content: message.content + event.text }
                  : message,
              ),
            );
          } else if (event.type === "error") {
            patch(answerId, { error: event.message });
          } else if (event.type === "done") {
            patch(answerId, { streaming: false });
          }
        }
      } catch (error) {
        if ((error as Error).name !== "AbortError") {
          patch(answerId, { error: (error as Error).message });
        }
      } finally {
        patch(answerId, { streaming: false });
        setBusy(false);
        abort.current = null;
      }
    },
    [busy, docId, messages, topK, llm, rewrite, patch],
  );

  const stop = useCallback(() => {
    abort.current?.abort();
  }, []);

  const handleIndex = useCallback(
    async (file: File, force: boolean) => {
      setIndexing({ stage: "extract", done: 0, total: 1 });
      setToast(null);
      try {
        for await (const event of indexDocument(file, force)) {
          if (event.type === "progress") {
            setIndexing({ stage: event.stage, done: event.done, total: event.total });
          } else if (event.type === "done" && event.report) {
            // Refresh first: the guard effect below drops a doc_id that is not in
            // the list yet, and the new document only appears after this call.
            await refresh();
            setDocId(event.report.doc_id);
            setMessages([]);
          } else if (event.type === "error") {
            setToast(event.message);
          }
        }
      } catch (error) {
        setToast((error as Error).message);
      } finally {
        setIndexing(null);
      }
    },
    [refresh, setDocId],
  );

  const handleDelete = useCallback(
    async (id: string) => {
      const record = docs.find((doc) => doc.doc_id === id);
      const ok = window.confirm(
        lang === "fa"
          ? `«${record?.title ?? id}» از ایندکس حذف شود؟`
          : `Remove "${record?.title ?? id}" from the index?`,
      );
      if (!ok) return;
      try {
        await deleteDocument(id);
        const remaining = await refresh();
        if (docId === id) {
          setDocId(remaining[0]?.doc_id ?? null);
          setMessages([]);
        }
      } catch (error) {
        setToast((error as Error).message);
      }
    },
    [docs, lang, docId, refresh, setDocId],
  );

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(null), 6000);
    return () => window.clearTimeout(timer);
  }, [toast]);

  const current = docs.find((doc) => doc.doc_id === docId) ?? null;
  const docMeta = current
    ? `${num(current.pages, lang)} ${lang === "fa" ? "صفحه" : "pages"} · ${num(
        current.chunks,
        lang,
      )} ${lang === "fa" ? "قطعه" : "chunks"}`
    : null;

  return (
    <div className="shell" data-sidebar={sidebarOpen ? "open" : "closed"}>
      <Sidebar
        copy={copy}
        lang={lang}
        theme={theme}
        onLang={setLang}
        onTheme={setTheme}
        health={health}
        docs={docs}
        docId={docId}
        onSelectDoc={(id) => {
          if (id !== docId) setMessages([]);
          setDocId(id);
        }}
        onDeleteDoc={handleDelete}
        llm={llm}
        embed={embed}
        topK={topK}
        rewrite={rewrite}
        onLlm={setLlm}
        onEmbed={setEmbed}
        onTopK={setTopK}
        onRewrite={setRewrite}
        indexing={indexing}
        onIndex={handleIndex}
        open={sidebarOpen}
        onClose={() => {
          if (isMobile) setSidebarOpen(false);
        }}
      />

      <div className="backdrop" data-open={sidebarOpen} onClick={() => setSidebarOpen(false)} />

      <main className="main">
        <Chat
          copy={copy}
          lang={lang}
          messages={messages}
          busy={busy}
          canChat={Boolean(docId)}
          docTitle={current?.title ?? null}
          docMeta={docMeta}
          sidebarOpen={sidebarOpen}
          onSend={send}
          onStop={stop}
          onMenu={toggleSidebar}
          onClear={() => setMessages([])}
        />
      </main>

      {toast && (
        <div className="toast" role="status">
          {toast}
        </div>
      )}
    </div>
  );
}
