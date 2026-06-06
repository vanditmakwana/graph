"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  ReactFlowProvider,
  useReactFlow,
  useNodesState,
  type Edge as RFEdge,
  type Node as RFNode,
  type NodeMouseHandler,
  type EdgeMouseHandler,
} from "reactflow";
import "reactflow/dist/style.css";
import { Search } from "lucide-react";

import type { GraphEdge, GraphNode, Highlight } from "@/lib/types";
import { colorForLabel } from "@/lib/utils";
import { computeLayout } from "@/lib/layout";
import { Input } from "@/components/ui/input";

interface GraphPanelProps {
  nodes: GraphNode[];
  edges: GraphEdge[];
  highlight: Highlight | null;
  focusNodeId: string | null;
  onSelectNode: (node: GraphNode) => void;
  onSelectEdge: (edge: GraphEdge) => void;
}

function GraphInner({
  nodes,
  edges,
  highlight,
  focusNodeId,
  onSelectNode,
  onSelectEdge,
}: GraphPanelProps) {
  const rf = useReactFlow();
  const [query, setQuery] = useState("");
  const positions = useMemo(() => computeLayout(nodes), [nodes]);

  const highlightNodeSet = useMemo(
    () => new Set(highlight?.nodes ?? []),
    [highlight]
  );
  const highlightEdgeSet = useMemo(
    () => new Set(highlight?.edges ?? []),
    [highlight]
  );
  const pathEdgeSet = useMemo(() => {
    const s = new Set<string>();
    highlight?.paths?.forEach((p) => p.forEach((step) => s.add(step.edge_id)));
    return s;
  }, [highlight]);

  const searchMatch = useMemo(() => {
    if (!query.trim()) return new Set<string>();
    const q = query.toLowerCase();
    return new Set(
      nodes.filter((n) => n.name.toLowerCase().includes(q)).map((n) => n.id)
    );
  }, [query, nodes]);

  const hasHighlight = highlightNodeSet.size > 0;

  const nodeById = useMemo(() => {
    const m = new Map<string, GraphNode>();
    nodes.forEach((n) => m.set(n.id, n));
    return m;
  }, [nodes]);
  const edgeById = useMemo(() => {
    const m = new Map<string, GraphEdge>();
    edges.forEach((e) => m.set(e.id, e));
    return m;
  }, [edges]);

  // Compute a node's visual style based on highlight / search state.
  const styleForNode = useCallback(
    (n: GraphNode, isHi: boolean, isSearch: boolean, dimmed: boolean) => {
      const color = colorForLabel(n.labels[0] || "Entity");
      return {
        background: color,
        color: "#fff",
        border: isSearch
          ? "3px solid #fde047"
          : isHi
          ? "3px solid #ffffff"
          : `1px solid ${color}`,
        borderRadius: 8,
        padding: "6px 10px",
        fontSize: 11,
        fontWeight: 600,
        width: 150,
        textAlign: "center" as const,
        opacity: dimmed ? 0.18 : 1,
        boxShadow: isHi ? "0 0 16px rgba(255,255,255,0.6)" : "none",
        transition: "opacity 0.3s, box-shadow 0.3s",
      };
    },
    []
  );

  // React Flow-managed node state so dragging persists.
  const [rfNodes, setRfNodes, onNodesChange] = useNodesState([]);

  // (Re)build nodes only when the graph data or layout changes — this resets
  // positions to the computed layout. Drags persist via onNodesChange below.
  useEffect(() => {
    setRfNodes(
      nodes.map((n) => {
        const isHi = highlightNodeSet.has(n.id);
        const isSearch = searchMatch.has(n.id);
        const dimmed =
          (hasHighlight && !isHi) || (searchMatch.size > 0 && !isSearch);
        return {
          id: n.id,
          position: positions[n.id] || { x: 0, y: 0 },
          data: { label: n.name },
          style: styleForNode(n, isHi, isSearch, dimmed),
        };
      })
    );
    // Intentionally excludes highlight/search: those only restyle (next effect),
    // they must not rebuild nodes and clobber dragged positions.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nodes, positions, setRfNodes]);

  // Restyle nodes in place when highlight/search changes — keeps dragged
  // positions intact (only the `style` field is replaced).
  useEffect(() => {
    setRfNodes((prev) =>
      prev.map((rn) => {
        const n = nodeById.get(rn.id);
        if (!n) return rn;
        const isHi = highlightNodeSet.has(n.id);
        const isSearch = searchMatch.has(n.id);
        const dimmed =
          (hasHighlight && !isHi) || (searchMatch.size > 0 && !isSearch);
        return { ...rn, style: styleForNode(n, isHi, isSearch, dimmed) };
      })
    );
  }, [highlightNodeSet, searchMatch, hasHighlight, nodeById, styleForNode, setRfNodes]);

  const rfEdges: RFEdge[] = useMemo(() => {
    return edges.map((e) => {
      const isPath = pathEdgeSet.has(e.id);
      const isHi = highlightEdgeSet.has(e.id) || isPath;
      const dimmed = hasHighlight && !isHi;
      return {
        id: e.id,
        source: e.source,
        target: e.target,
        label: isHi ? e.name : undefined,
        labelStyle: { fill: "#e2e8f0", fontSize: 10 },
        labelBgStyle: { fill: "#0f172a", fillOpacity: 0.8 },
        animated: isPath,
        className: isPath ? "path-highlight" : undefined,
        style: {
          stroke: isPath ? "#fde047" : isHi ? "#94a3b8" : "#475569",
          strokeWidth: isPath ? 3 : isHi ? 2 : 1,
          opacity: dimmed ? 0.08 : 1,
          transition: "opacity 0.3s",
        },
      };
    });
  }, [edges, highlightEdgeSet, pathEdgeSet, hasHighlight]);

  // Read a node's *current* position (after any drag), falling back to layout.
  const currentPos = useCallback(
    (id: string) => rf.getNode(id)?.position ?? positions[id],
    [rf, positions]
  );

  // Center the view on highlighted nodes when a chat answer arrives.
  useEffect(() => {
    if (!highlight || highlight.nodes.length === 0) return;
    const focus = highlight.nodes
      .map((id) => currentPos(id))
      .filter(Boolean) as { x: number; y: number }[];
    if (focus.length === 0) return;
    const xs = focus.map((p) => p.x);
    const ys = focus.map((p) => p.y);
    const cx = (Math.min(...xs) + Math.max(...xs)) / 2;
    const cy = (Math.min(...ys) + Math.max(...ys)) / 2;
    const t = setTimeout(
      () => rf.setCenter(cx + 75, cy, { zoom: 0.8, duration: 800 }),
      50
    );
    return () => clearTimeout(t);
  }, [highlight, currentPos, rf]);

  // Center on a node chosen from search/chat chips.
  useEffect(() => {
    if (!focusNodeId) return;
    const p = currentPos(focusNodeId);
    if (p) rf.setCenter(p.x + 75, p.y, { zoom: 1.3, duration: 700 });
  }, [focusNodeId, currentPos, rf]);

  const onNodeClick: NodeMouseHandler = useCallback(
    (_, node) => {
      const n = nodeById.get(node.id);
      if (n) onSelectNode(n);
      // Zoom straight to the clicked node so you don't have to scroll in.
      const p = node.position ?? currentPos(node.id);
      if (p) rf.setCenter(p.x + 75, p.y, { zoom: 1.6, duration: 500 });
    },
    [nodeById, onSelectNode, rf, currentPos]
  );
  const onEdgeClick: EdgeMouseHandler = useCallback(
    (_, edge) => {
      const e = edgeById.get(edge.id);
      if (e) onSelectEdge(e);
    },
    [edgeById, onSelectEdge]
  );

  const submitSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const first = nodes.find((n) =>
      n.name.toLowerCase().includes(query.trim().toLowerCase())
    );
    if (first) {
      const p = currentPos(first.id);
      if (p) rf.setCenter(p.x + 75, p.y, { zoom: 1.4, duration: 700 });
    }
  };

  return (
    <div className="relative h-full w-full">
      <form
        onSubmit={submitSearch}
        className="absolute left-3 top-3 z-10 flex w-72 items-center gap-2 rounded-md border border-border bg-card/90 px-2 py-1 backdrop-blur"
      >
        <Search className="h-4 w-4 text-muted-foreground" />
        <Input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search nodes…"
          className="h-8 border-0 bg-transparent px-0 focus-visible:ring-0"
        />
      </form>

      <ReactFlow
        nodes={rfNodes}
        edges={rfEdges}
        onNodesChange={onNodesChange}
        onNodeClick={onNodeClick}
        onEdgeClick={onEdgeClick}
        nodesDraggable
        minZoom={0.05}
        maxZoom={4}
        zoomOnDoubleClick
        fitView
        fitViewOptions={{ padding: 0.25, maxZoom: 1.2 }}
        proOptions={{ hideAttribution: true }}
      >
        <Background color="#1e293b" gap={24} />
        <Controls className="!bg-card !border-border" />
        <MiniMap
          pannable
          zoomable
          nodeColor={(n) => (n.style?.background as string) || "#64748b"}
          maskColor="rgba(2,6,23,0.7)"
          className="!bg-card"
        />
      </ReactFlow>
    </div>
  );
}

export function GraphPanel(props: GraphPanelProps) {
  return (
    <ReactFlowProvider>
      <GraphInner {...props} />
    </ReactFlowProvider>
  );
}
