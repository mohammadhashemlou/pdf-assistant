"use client";

import { useState } from "react";

import type { Copy } from "@/lib/i18n";
import { num } from "@/lib/i18n";
import type { Lang, Source } from "@/lib/types";
import { BookIcon, ChevronIcon } from "./Icons";

type Props = {
  copy: Copy;
  lang: Lang;
  sources: Source[];
  mode?: string;
};

export default function Sources({ copy, lang, sources, mode }: Props) {
  const [open, setOpen] = useState(false);

  if (!sources.length) return null;

  return (
    <div className="sources">
      <button type="button" className="sources-toggle" onClick={() => setOpen((v) => !v)}>
        <BookIcon size={14} />
        <span>{copy.sources}</span>
        <span className="sources-count">{num(sources.length, lang)}</span>
        <ChevronIcon open={open} size={13} />
      </button>

      {open && (
        <div className="sources-body">
          {mode === "overview" && <div className="notice">{copy.overviewNote}</div>}
          {sources.map((source) => (
            <div key={source.n} className="source-card">
              <div className="source-head">
                <span className="pill">
                  {copy.page} {num(source.page, lang)}
                </span>
                {source.section && <span>{source.section}</span>}
                <span style={{ marginInlineStart: "auto", direction: "ltr" }}>
                  {num(source.score.toFixed(2), lang)}
                </span>
              </div>
              <div className="source-preview">{source.preview}…</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
