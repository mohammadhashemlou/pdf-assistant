import type { AskBody, DocRecord, Health, StreamEvent } from "./types";

const BASE = process.env.NEXT_PUBLIC_API_BASE ?? "";

/** Read an SSE body and hand each JSON payload to the caller as it arrives. */
async function* readEvents(response: Response): AsyncGenerator<StreamEvent> {
  if (!response.ok || !response.body) {
    const detail = await response.text().catch(() => "");
    throw new Error(detail || `HTTP ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let split = buffer.indexOf("\n\n");
    while (split >= 0) {
      const block = buffer.slice(0, split);
      buffer = buffer.slice(split + 2);
      for (const line of block.split("\n")) {
        if (!line.startsWith("data:")) continue;
        const raw = line.slice(5).trim();
        if (!raw) continue;
        try {
          yield JSON.parse(raw) as StreamEvent;
        } catch {
          // a partial frame; the next chunk will complete it
        }
      }
      split = buffer.indexOf("\n\n");
    }
  }
}

export async function fetchHealth(): Promise<Health> {
  const res = await fetch(`${BASE}/api/health`, { cache: "no-store" });
  if (!res.ok) throw new Error(`health ${res.status}`);
  return res.json();
}

export async function fetchDocuments(): Promise<DocRecord[]> {
  const res = await fetch(`${BASE}/api/documents`, { cache: "no-store" });
  if (!res.ok) throw new Error(`documents ${res.status}`);
  return res.json();
}

export async function deleteDocument(docId: string): Promise<void> {
  const res = await fetch(`${BASE}/api/documents/${docId}`, { method: "DELETE" });
  if (!res.ok) throw new Error(`delete ${res.status}`);
}

export async function* indexDocument(
  file: File,
  force: boolean,
): AsyncGenerator<StreamEvent> {
  const form = new FormData();
  form.append("file", file);
  form.append("force", String(force));

  const res = await fetch(`${BASE}/api/documents`, { method: "POST", body: form });
  yield* readEvents(res);
}

export async function* ask(body: AskBody, signal?: AbortSignal): AsyncGenerator<StreamEvent> {
  const res = await fetch(`${BASE}/api/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  yield* readEvents(res);
}
