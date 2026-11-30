"use client";

import { useEffect, useRef, useState } from "react";

import type { Copy } from "@/lib/i18n";
import type { Lang, Message } from "@/lib/types";
import { CopyIcon, MenuIcon, SendIcon, SparkIcon, StopIcon, TrashIcon } from "./Icons";
import Sources from "./Sources";

type Props = {
  copy: Copy;
  lang: Lang;
  messages: Message[];
  busy: boolean;
  canChat: boolean;
  docTitle: string | null;
  docMeta: string | null;
  sidebarOpen: boolean;
  onSend: (text: string) => void;
  onStop: () => void;
  onMenu: () => void;
  onClear: () => void;
};

export default function Chat(props: Props) {
  const {
    copy,
    lang,
    messages,
    busy,
    canChat,
    docTitle,
    docMeta,
    sidebarOpen,
    onSend,
    onStop,
    onMenu,
    onClear,
  } = props;
  const [draft, setDraft] = useState("");
  const [copied, setCopied] = useState<string | null>(null);
  const scroller = useRef<HTMLDivElement>(null);
  const area = useRef<HTMLTextAreaElement>(null);

  // Keep the newest message in view, but only when the reader is already at the
  // bottom — otherwise scrolling up to re-read an answer would fight the stream.
  useEffect(() => {
    const node = scroller.current;
    if (!node) return;
    const nearBottom = node.scrollHeight - node.scrollTop - node.clientHeight < 160;
    if (nearBottom) node.scrollTo({ top: node.scrollHeight });
  }, [messages]);

  useEffect(() => {
    const node = area.current;
    if (!node) return;
    node.style.height = "auto";
    node.style.height = `${Math.min(node.scrollHeight, 160)}px`;
  }, [draft]);

  function submit() {
    const text = draft.trim();
    if (!text || busy || !canChat) return;
    setDraft("");
    onSend(text);
  }

  async function handleCopy(id: string, content: string) {
    try {
      await navigator.clipboard.writeText(content);
      setCopied(id);
      setTimeout(() => setCopied(null), 1400);
    } catch {
      /* clipboard can be blocked; the answer is still selectable */
    }
  }

  return (
    <>
      <div className="topbar">
        <button
          type="button"
          className="icon-button sidebar-toggle"
          onClick={onMenu}
          title={copy.toggleSidebar}
          aria-label={copy.toggleSidebar}
          aria-expanded={sidebarOpen}
        >
          <MenuIcon size={16} />
        </button>
        <div style={{ minWidth: 0 }}>
          <div className="topbar-title">{docTitle ?? copy.title}</div>
          {docMeta && <div className="topbar-meta">{docMeta}</div>}
        </div>
        <div className="topbar-actions">
          {messages.length > 0 && (
            <button
              type="button"
              className="icon-button"
              onClick={onClear}
              title={copy.clear}
              aria-label={copy.clear}
            >
              <TrashIcon size={14} />
            </button>
          )}
        </div>
      </div>

      <div className="chat-scroll" ref={scroller}>
        <div className="chat-inner">
          {messages.length === 0 && (
            <div className="empty">
              <h1>{canChat ? copy.title : copy.emptyTitle}</h1>
              <p>{copy.emptyBody}</p>
              {canChat && (
                <div className="suggestions">
                  {copy.suggestions.map((text) => (
                    <button
                      key={text}
                      type="button"
                      className="suggestion"
                      onClick={() => onSend(text)}
                    >
                      {text}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          {messages.map((message) => (
            <div key={message.id} className="msg" data-role={message.role}>
              <div className="msg-body">
                {message.role === "assistant" && message.streaming && !message.content ? (
                  <div className="thinking">
                    <span className="dots">
                      <i />
                      <i />
                      <i />
                    </span>
                    {copy.thinking}
                  </div>
                ) : (
                  <div className="bubble" dir="auto">
                    {message.content}
                    {message.streaming && message.content && <span className="caret" />}
                  </div>
                )}

                {message.error && <div className="error-box">{message.error}</div>}

                {message.role === "assistant" && !message.streaming && message.content && (
                  <div className="msg-actions">
                    <button
                      type="button"
                      className="button button-ghost"
                      style={{ padding: "2px 8px", fontSize: 11 }}
                      onClick={() => handleCopy(message.id, message.content)}
                    >
                      <CopyIcon size={12} />
                      {copied === message.id ? copy.copied : copy.copy}
                    </button>
                  </div>
                )}

                {message.role === "assistant" && (
                  <Sources
                    copy={copy}
                    lang={lang}
                    sources={message.sources ?? []}
                    mode={message.mode}
                  />
                )}
              </div>
              {/* The avatar comes after the body in the DOM so that anchoring the
                  row to the inline-end puts it on the outer edge in both
                  directions — right of the text in English, left in Persian. */}
              {message.role === "assistant" && (
                <span className="avatar">
                  <SparkIcon size={14} />
                </span>
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="composer-wrap">
        <div className="composer">
          <textarea
            ref={area}
            rows={1}
            value={draft}
            placeholder={canChat ? copy.placeholder : copy.emptyTitle}
            disabled={!canChat}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                submit();
              }
            }}
          />
          {busy ? (
            <button
              type="button"
              className="send-button"
              onClick={onStop}
              aria-label={copy.stopped}
              title={copy.stopped}
            >
              <StopIcon size={14} />
            </button>
          ) : (
            <button
              type="button"
              className="send-button"
              onClick={submit}
              disabled={!draft.trim() || !canChat}
              aria-label={copy.send}
              title={copy.send}
            >
              <SendIcon size={15} />
            </button>
          )}
        </div>
        <div className="composer-hint">Enter ↵ · Shift+Enter</div>
      </div>
    </>
  );
}
