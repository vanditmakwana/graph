"use client";

import { useEffect, useMemo, useState } from "react";
import { Loader2, Database, Upload, RotateCcw } from "lucide-react";

import { api } from "@/lib/api";
import type {
  ChatResponse,
  GraphEdge,
  GraphNode,
  GraphResponse,
  GraphStats,
  Highlight,
} from "@/lib/types";
import { GraphPanel } from "@/components/graph/GraphPanel";
import { ChatPanel } from "@/components/chat/ChatPanel";
import { DetailsPanel } from "@/components/graph/DetailsPanel";
import { UploadDialog } from "@/components/upload/UploadDialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { colorForLabel } from "@/lib/utils";

export default function Home() {
  const [nodes, setNodes] = useState<GraphNode[]>([]);
  const [edges, setEdges] = useState<GraphEdge[]>([]);
  const [stats, setStats] = useState<GraphStats | null>(null);
  const [llmEnabled, setLlmEnabled] = useState(false);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [highlight, setHighlight] = useState<Highlight | null>(null);
  const [focusNodeId, setFocusNodeId] = useState<string | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<GraphEdge | null>(null);

  const [uploadOpen, setUploadOpen] = useState(false);
  const [sourceName, setSourceName] = useState<string>("sample graph");
  const [resetting, setResetting] = useState(false);

  const applyGraph = (graph: GraphResponse, source: string) => {
    setNodes(graph.nodes);
    setEdges(graph.edges);
    setStats(graph.stats);
    setSourceName(source);
    setHighlight(null);
    setSelectedNode(null);
    setSelectedEdge(null);
    setFocusNodeId(null);
  };

  useEffect(() => {
    (async () => {
      try {
        const [graph, health] = await Promise.all([api.getGraph(), api.health()]);
        applyGraph(graph, "loaded graph");
        setLlmEnabled(health.llm_enabled);
      } catch (e) {
        setLoadError(e instanceof Error ? e.message : "Failed to load graph");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const handleReset = async () => {
    setResetting(true);
    try {
      const graph = await api.reset();
      applyGraph(graph, "sample graph");
    } catch {
      /* ignore */
    } finally {
      setResetting(false);
    }
  };

  const nodeById = useMemo(() => {
    const m = new Map<string, GraphNode>();
    nodes.forEach((n) => m.set(n.id, n));
    return m;
  }, [nodes]);

  const nodeName = (id: string) => nodeById.get(id)?.name ?? id;

  const handleResponse = (resp: ChatResponse) => {
    setHighlight({
      nodes: resp.relevant_nodes,
      edges: resp.relevant_edges,
      paths: resp.paths,
    });
    setSelectedNode(null);
    setSelectedEdge(null);
  };

  const handleFocusNode = (id: string) => {
    setFocusNodeId(id);
    // toggle to retrigger centering even on repeat clicks
    setTimeout(() => setFocusNodeId((cur) => (cur === id ? id : cur)), 0);
    const n = nodeById.get(id);
    if (n) setSelectedNode(n);
  };

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center gap-2 text-muted-foreground">
        <Loader2 className="h-5 w-5 animate-spin" /> Loading knowledge graph…
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="flex h-screen flex-col items-center justify-center gap-3 p-8 text-center">
        <Database className="h-8 w-8 text-red-400" />
        <p className="text-lg font-semibold">Couldn&apos;t reach the backend</p>
        <p className="max-w-md text-sm text-muted-foreground">{loadError}</p>
        <p className="text-sm text-muted-foreground">
          Make sure the FastAPI server is running on{" "}
          <code className="font-mono">{process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}</code>
        </p>
      </div>
    );
  }

  return (
    <main className="flex h-screen flex-col overflow-hidden">
      {/* Top bar */}
      <header className="flex items-center justify-between border-b border-border px-4 py-2">
        <div className="flex items-center gap-2">
          <Database className="h-5 w-5 text-primary" />
          <h1 className="text-sm font-bold">Graph AI Chat Explorer</h1>
          <span className="hidden text-xs text-muted-foreground sm:inline">· {sourceName}</span>
        </div>
        <div className="flex items-center gap-3">
          {stats && (
            <div className="flex items-center gap-3 text-xs text-muted-foreground">
              <span>{stats.node_count} nodes</span>
              <span>{stats.edge_count} edges</span>
              <div className="hidden gap-1 lg:flex">
                {Object.keys(stats.labels)
                  .sort()
                  .slice(0, 6)
                  .map((l) => (
                    <Badge key={l} color={colorForLabel(l)}>
                      {l} {stats.labels[l]}
                    </Badge>
                  ))}
              </div>
            </div>
          )}
          <Button size="sm" variant="secondary" onClick={() => setUploadOpen(true)}>
            <Upload className="h-4 w-4" /> Upload graph
          </Button>
          <Button size="sm" variant="ghost" onClick={handleReset} disabled={resetting}>
            {resetting ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <RotateCcw className="h-4 w-4" />
            )}
            Sample
          </Button>
        </div>
      </header>

      <UploadDialog
        open={uploadOpen}
        onClose={() => setUploadOpen(false)}
        onLoaded={(graph, name) => applyGraph(graph, name)}
      />

      {/* Split layout */}
      <div className="flex flex-1 overflow-hidden">
        <section className="w-[38%] min-w-[340px] max-w-[520px] border-r border-border">
          <ChatPanel
            nodeById={nodeById}
            onResponse={handleResponse}
            onFocusNode={handleFocusNode}
            llmEnabled={llmEnabled}
          />
        </section>

        <section className="relative flex-1">
          <GraphPanel
            nodes={nodes}
            edges={edges}
            highlight={highlight}
            focusNodeId={focusNodeId}
            onSelectNode={(n) => {
              setSelectedNode(n);
              setSelectedEdge(null);
            }}
            onSelectEdge={(e) => {
              setSelectedEdge(e);
              setSelectedNode(null);
            }}
          />
          <DetailsPanel
            node={selectedNode}
            edge={selectedEdge}
            nodeName={nodeName}
            onClose={() => {
              setSelectedNode(null);
              setSelectedEdge(null);
            }}
          />
          {highlight && (
            <button
              onClick={() => setHighlight(null)}
              className="absolute right-3 top-3 z-10 rounded-md border border-border bg-card/90 px-3 py-1 text-xs backdrop-blur hover:bg-accent"
            >
              Clear highlight
            </button>
          )}
        </section>
      </div>
    </main>
  );
}
