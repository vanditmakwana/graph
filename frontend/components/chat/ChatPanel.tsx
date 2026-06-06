"use client";

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import { Send, Sparkles, Loader2, Network } from "lucide-react";

import { api } from "@/lib/api";
import type { ChatMessage, ChatResponse, GraphNode } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { colorForLabel } from "@/lib/utils";

interface ChatPanelProps {
  nodeById: Map<string, GraphNode>;
  onResponse: (resp: ChatResponse) => void;
  onFocusNode: (id: string) => void;
  llmEnabled: boolean;
}

const SUGGESTIONS = [
  "Who is connected to Microsoft through engineering teams?",
  "What projects use Python?",
  "How is OpenAI related to NVIDIA?",
  "Which teams work on Copilot?",
];

export function ChatPanel({ nodeById, onResponse, onFocusNode, llmEnabled }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, loading]);

  const send = async (text: string) => {
    const message = text.trim();
    if (!message || loading) return;
    setError(null);
    const history = messages.map((m) => ({ role: m.role, content: m.content }));
    setMessages((prev) => [...prev, { role: "user", content: message }]);
    setInput("");
    setLoading(true);
    try {
      const resp = await api.chat(message, history);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: resp.answer, response: resp },
      ]);
      onResponse(resp);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="flex items-center gap-2 border-b border-border px-4 py-3">
        <Sparkles className="h-5 w-5 text-primary" />
        <div>
          <h2 className="text-sm font-semibold">Graph AI Chat</h2>
          <p className="text-xs text-muted-foreground">
            {llmEnabled ? "Ask about entities, relationships & paths" : "Heuristic mode (no API key set)"}
          </p>
        </div>
      </div>

      {/* Messages */}
      <div ref={scrollRef} className="flex-1 space-y-4 overflow-auto scroll-thin p-4">
        {messages.length === 0 && (
          <div className="space-y-3">
            <p className="text-sm text-muted-foreground">
              Ask a question about the knowledge graph. The AI analyzes nodes,
              relationships and paths, then highlights them on the right.
            </p>
            <div className="flex flex-col gap-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => send(s)}
                  className="rounded-md border border-border bg-secondary/50 px-3 py-2 text-left text-sm transition-colors hover:bg-accent"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={m.role === "user" ? "flex justify-end" : "flex justify-start"}>
            <div
              className={
                m.role === "user"
                  ? "max-w-[85%] rounded-2xl rounded-br-sm bg-primary px-4 py-2 text-sm text-primary-foreground"
                  : "max-w-[90%] space-y-2 rounded-2xl rounded-bl-sm bg-secondary px-4 py-3 text-sm"
              }
            >
              {m.role === "assistant" ? (
                <div className="prose-chat space-y-2 [&_li]:ml-4 [&_li]:list-disc [&_p]:leading-relaxed">
                  <ReactMarkdown>{m.content}</ReactMarkdown>
                </div>
              ) : (
                m.content
              )}

              {/* Referenced entity chips */}
              {m.response && m.response.relevant_nodes.length > 0 && (
                <div className="flex flex-wrap gap-1 border-t border-border/60 pt-2">
                  {m.response.relevant_nodes.slice(0, 12).map((id) => {
                    const node = nodeById.get(id);
                    if (!node) return null;
                    return (
                      <button key={id} onClick={() => onFocusNode(id)}>
                        <Badge
                          color={colorForLabel(node.labels[0])}
                          className="cursor-pointer hover:brightness-125"
                        >
                          {node.name}
                        </Badge>
                      </button>
                    );
                  })}
                </div>
              )}

              {/* Path summary */}
              {m.response && m.response.paths.length > 0 && (
                <div className="border-t border-border/60 pt-2 text-xs text-muted-foreground">
                  <div className="mb-1 flex items-center gap-1 font-semibold">
                    <Network className="h-3 w-3" /> Traversal paths
                  </div>
                  {m.response.paths.slice(0, 3).map((path, pi) => (
                    <div key={pi} className="mb-1 font-mono text-[11px] leading-tight">
                      {path
                        .map(
                          (s) =>
                            `${nodeById.get(s.source)?.name ?? s.source} →[${s.relation}]→ ${
                              nodeById.get(s.target)?.name ?? s.target
                            }`
                        )
                        .join("  ")}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin" /> Analyzing graph…
          </div>
        )}
        {error && (
          <div className="rounded-md border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-400">
            {error}
          </div>
        )}
      </div>

      {/* Input */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
        className="flex items-center gap-2 border-t border-border p-3"
      >
        <Input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about the graph…"
          disabled={loading}
        />
        <Button type="submit" size="icon" disabled={loading || !input.trim()}>
          <Send className="h-4 w-4" />
        </Button>
      </form>
    </div>
  );
}
