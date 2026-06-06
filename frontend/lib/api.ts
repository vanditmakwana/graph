import type {
  ChatResponse,
  GraphNode,
  GraphResponse,
  SearchResponse,
} from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function http<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`API ${res.status}: ${text || res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => http<{ status: string; llm_enabled: boolean; model: string }>("/api/health"),

  getGraph: () => http<GraphResponse>("/api/graph"),

  getNode: (id: string) => http<GraphNode>(`/api/node/${encodeURIComponent(id)}`),

  search: (q: string) =>
    http<SearchResponse>(`/api/search?q=${encodeURIComponent(q)}&limit=10`),

  chat: (message: string, history: { role: string; content: string }[]) =>
    http<ChatResponse>("/api/chat", {
      method: "POST",
      body: JSON.stringify({ message, history }),
    }),

  upload: async (file: File): Promise<GraphResponse> => {
    const fd = new FormData();
    fd.append("file", file);
    // NOTE: do not set Content-Type — the browser adds the multipart boundary.
    const res = await fetch(`${API_URL}/api/upload`, { method: "POST", body: fd });
    if (!res.ok) {
      let detail = res.statusText;
      try {
        const j = await res.json();
        detail = j.detail || detail;
      } catch {
        /* ignore */
      }
      throw new Error(detail);
    }
    return res.json() as Promise<GraphResponse>;
  },

  reset: () => http<GraphResponse>("/api/reset", { method: "POST" }),
};
