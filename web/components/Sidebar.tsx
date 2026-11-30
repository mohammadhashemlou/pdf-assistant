"use client";

import { useRef, useState } from "react";

import type { Copy } from "@/lib/i18n";
import { num } from "@/lib/i18n";
import { isThinkingModel, splitModels } from "@/lib/models";
import type { DocRecord, Health, Lang, Theme } from "@/lib/types";
import { MoonIcon, SunIcon, TrashIcon, UploadIcon } from "./Icons";

export type Indexing = { stage: string; done: number; total: number } | null;

type Props = {
  copy: Copy;
  lang: Lang;
  theme: Theme;
  onLang: (lang: Lang) => void;
  onTheme: (theme: Theme) => void;
  health: Health | null;
  docs: DocRecord[];
  docId: string | null;
  onSelectDoc: (docId: string) => void;
  onDeleteDoc: (docId: string) => void;
  llm: string;
  embed: string;
  topK: number;
  rewrite: boolean;
  onLlm: (model: string) => void;
  onEmbed: (model: string) => void;
  onTopK: (value: number) => void;
  onRewrite: (value: boolean) => void;
  indexing: Indexing;
  onIndex: (file: File, force: boolean) => void;
  open: boolean;
  onClose: () => void;
};

export default function Sidebar(props: Props) {
  const {
    copy,
    lang,
    theme,
    onLang,
    onTheme,
    health,
    docs,
    docId,
    onSelectDoc,
    onDeleteDoc,
    llm,
    embed,
    topK,
    rewrite,
    onLlm,
    onEmbed,
    onTopK,
    onRewrite,
    indexing,
    onIndex,
    open,
    onClose,
  } = props;

  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [force, setForce] = useState(false);
  const [dragging, setDragging] = useState(false);

  const models = health?.models ?? [];
  const { llm: llmOptions, embed: embedOptions } = splitModels(models, embed);
  const thinking = llm ? isThinkingModel(llm) : false;
  const offline = health ? !health.ollama_up : false;

  const stageLabel: Record<string, string> = {
    extract: copy.stageExtract,
    embed: copy.stageEmbed,
    store: copy.stageStore,
  };

  const ratio = indexing
    ? indexing.total > 0
      ? Math.min(1, indexing.done / indexing.total)
      : 0
    : 0;

  return (
    <aside className="sidebar" data-open={open}>
      <div className="sidebar-scroll">
        <div className="brand">
          <span className="brand-mark">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path
                d="M7 3h7l4 4v14H7z"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinejoin="round"
              />
              <path d="M14 3v4h4" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
              <path d="M10 12h5M10 16h5" stroke="currentColor" strokeWidth="1.6" />
            </svg>
          </span>
          <div style={{ minWidth: 0 }}>
            <div className="brand-title">{copy.title}</div>
            <div className="brand-sub">{copy.tagline}</div>
          </div>
        </div>

        <div className="row-between" style={{ marginBottom: 6 }}>
          <div className="segmented" style={{ flex: 1 }}>
            <button type="button" data-active={lang === "fa"} onClick={() => onLang("fa")}>
              فارسی
            </button>
            <button type="button" data-active={lang === "en"} onClick={() => onLang("en")}>
              English
            </button>
          </div>
          <button
            type="button"
            className="icon-button"
            onClick={() => onTheme(theme === "dark" ? "light" : "dark")}
            title={copy.darkMode}
            aria-label={copy.darkMode}
          >
            {theme === "dark" ? <SunIcon size={15} /> : <MoonIcon size={15} />}
          </button>
        </div>

        <div className="section-title">{copy.models}</div>

        <div className="hint" style={{ marginBottom: 8 }}>
          <span style={{ direction: "ltr", unicodeBidi: "plaintext" }}>
            {copy.server}: {health?.ollama_host ?? "…"}
          </span>
          <br />
          {copy.hostHint}
        </div>

        <div className="field">
          <label className="field-label" htmlFor="llm">
            {copy.llm}
          </label>
          <select
            id="llm"
            className="select"
            value={llm}
            disabled={!llmOptions.length}
            onChange={(event) => onLlm(event.target.value)}
          >
            {llmOptions.map((model) => (
              <option key={model} value={model}>
                {model}
              </option>
            ))}
          </select>
          {thinking && <div className="hint" style={{ color: "var(--accent-text)" }}>⚠ {copy.thinkingHint}</div>}
        </div>

        <div className="field">
          <label className="field-label" htmlFor="embed">
            {copy.embed}
            <span className="help" title={copy.embedHint} aria-label={copy.embedHint}>
              ?
            </span>
          </label>
          <select
            id="embed"
            className="select"
            value={embed}
            disabled={!embedOptions.length}
            onChange={(event) => onEmbed(event.target.value)}
          >
            {embedOptions.map((model) => (
              <option key={model} value={model}>
                {model}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <div className="row-between">
            <label className="field-label" htmlFor="topk">
              {copy.topk}
              <span className="help" title={copy.topkHint} aria-label={copy.topkHint}>
                ?
              </span>
            </label>
            <span className="chip">{num(topK, lang)}</span>
          </div>
          <input
            id="topk"
            className="range"
            type="range"
            min={3}
            max={12}
            step={1}
            value={topK}
            onChange={(event) => onTopK(Number(event.target.value))}
          />
        </div>

        <label className="check" title={copy.rewriteHint}>
          <input type="checkbox" checked={rewrite} onChange={(e) => onRewrite(e.target.checked)} />
          {copy.rewrite}
        </label>

        <div className="section-title">{copy.document}</div>

        <div
          className="dropzone"
          data-drag={dragging}
          role="button"
          tabIndex={0}
          onClick={() => inputRef.current?.click()}
          onKeyDown={(event) => {
            if (event.key === "Enter" || event.key === " ") inputRef.current?.click();
          }}
          onDragOver={(event) => {
            event.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(event) => {
            event.preventDefault();
            setDragging(false);
            const dropped = event.dataTransfer.files?.[0];
            if (dropped) setFile(dropped);
          }}
        >
          <strong>{file ? file.name : copy.drop}</strong>
          {!file && <span>{copy.upload}</span>}
          <input
            ref={inputRef}
            type="file"
            accept="application/pdf,.pdf"
            hidden
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          />
        </div>

        <label className="check" style={{ marginTop: 8 }}>
          <input type="checkbox" checked={force} onChange={(e) => setForce(e.target.checked)} />
          {copy.reindex}
        </label>

        <button
          type="button"
          className="button button-primary button-block"
          style={{ marginTop: 6 }}
          disabled={!file || indexing !== null || offline}
          onClick={() => file && onIndex(file, force)}
        >
          <UploadIcon size={14} />
          {indexing ? copy.indexing : copy.index}
        </button>

        <p className="index-hint">{copy.indexHint}</p>

        {indexing && (
          <div className="progress">
            <div className="progress-bar">
              <span style={{ width: `${Math.round(ratio * 100)}%` }} />
            </div>
            <div className="progress-label">
              <span>{stageLabel[indexing.stage] ?? indexing.stage}</span>
              <span>
                {num(indexing.done, lang)} / {num(indexing.total, lang)}
              </span>
            </div>
          </div>
        )}

      </div>

      {/* The document list is the only part that grows without bound, so it gets
          its own scroll area instead of pushing the footer off the screen. */}
      <div className="sidebar-docs">
        <div className="section-title">{copy.documents}</div>
        <div className="doc-list">
          {docs.length === 0 && <div className="hint">{copy.noDocs}</div>}
          {docs.map((doc) => (
            <div
              key={doc.doc_id}
              className="doc-item"
              data-active={doc.doc_id === docId}
              role="button"
              tabIndex={0}
              onClick={() => {
                onSelectDoc(doc.doc_id);
                onClose();
              }}
              onKeyDown={(event) => {
                if (event.key === "Enter") onSelectDoc(doc.doc_id);
              }}
            >
              <div className="doc-item-body">
                <div className="doc-item-title" title={doc.title}>
                  {doc.title}
                </div>
                <div className="doc-item-meta">
                  {num(doc.pages, lang)} {lang === "fa" ? "صفحه" : "pages"} ·{" "}
                  {num(doc.chunks, lang)} {lang === "fa" ? "قطعه" : "chunks"}
                </div>
              </div>
              <button
                type="button"
                className="doc-delete"
                title={copy.deleteDoc}
                aria-label={copy.deleteDoc}
                onClick={(event) => {
                  event.stopPropagation();
                  onDeleteDoc(doc.doc_id);
                }}
              >
                <TrashIcon />
              </button>
            </div>
          ))}
        </div>
      </div>

      <div className="sidebar-foot">
        <div>
          <span className="status-dot" data-off={offline} />
          {offline ? copy.disconnected : copy.connected}
          {health && !offline ? ` · ${num(health.models.length, lang)}` : ""}
        </div>
        <div style={{ direction: "ltr", unicodeBidi: "plaintext" }}>
          {copy.activeModel}: {llm || "—"}
        </div>
      </div>
    </aside>
  );
}
