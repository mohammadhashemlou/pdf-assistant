export type Lang = "fa" | "en";
export type Theme = "light" | "dark";

export type Source = {
  n: number;
  page: number;
  section: string;
  score: number;
  preview: string;
};

export type DocRecord = {
  doc_id: string;
  title: string;
  filename: string;
  pages: number;
  chunks: number;
  chars: number;
  llm_model: string;
  embed_model: string;
  indexed_at: string;
};

export type Health = {
  ollama_host: string;
  llm_model: string;
  embed_model: string;
  ollama_up: boolean;
  models: string[];
  missing: string[];
  chunks: number;
  documents: number;
};

export type IndexReport = {
  doc_id: string;
  title: string;
  pages: number;
  chunks: number;
  chars: number;
  seconds: number;
  skipped: boolean;
};

export type Message = {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  mode?: "search" | "overview" | "chat";
  streaming?: boolean;
  error?: string;
};

export type AskBody = {
  question: string;
  doc_id: string | null;
  history: { role: string; content: string }[];
  k: number;
  model: string | null;
  rewrite: boolean;
};

export type StreamEvent =
  | { type: "sources"; sources: Source[]; query: string; mode: "search" | "overview" | "chat" }
  | { type: "thinking"; text: string }
  | { type: "token"; text: string }
  | { type: "progress"; stage: string; done: number; total: number }
  | { type: "done"; answer?: string; refused?: boolean; mode?: string; report?: IndexReport }
  | { type: "error"; message: string; kind?: string };
