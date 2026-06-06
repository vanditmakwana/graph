"use client";

import { X } from "lucide-react";
import type { GraphEdge, GraphNode } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { colorForLabel } from "@/lib/utils";

interface DetailsPanelProps {
  node: GraphNode | null;
  edge: GraphEdge | null;
  nodeName: (id: string) => string;
  onClose: () => void;
}

export function DetailsPanel({ node, edge, nodeName, onClose }: DetailsPanelProps) {
  if (!node && !edge) return null;

  return (
    <div className="absolute bottom-3 right-3 z-10 max-h-[60%] w-80 overflow-auto scroll-thin rounded-lg border border-border bg-card/95 p-4 shadow-xl backdrop-blur">
      <div className="mb-2 flex items-start justify-between gap-2">
        <h3 className="text-sm font-semibold">
          {node ? "Node details" : "Relationship details"}
        </h3>
        <Button variant="ghost" size="icon" className="h-6 w-6" onClick={onClose}>
          <X className="h-4 w-4" />
        </Button>
      </div>

      {node && (
        <div className="space-y-3 text-sm">
          <div className="text-base font-bold">{node.name}</div>
          <div className="flex flex-wrap gap-1">
            {node.labels.map((l) => (
              <Badge key={l} color={colorForLabel(l)}>
                {l}
              </Badge>
            ))}
          </div>
          {node.summary && (
            <p className="text-muted-foreground">{node.summary}</p>
          )}
          {Object.keys(node.attributes || {}).length > 0 && (
            <div>
              <div className="mb-1 text-xs font-semibold uppercase text-muted-foreground">
                Attributes
              </div>
              <dl className="space-y-1">
                {Object.entries(node.attributes).map(([k, v]) => (
                  <div key={k} className="flex justify-between gap-2">
                    <dt className="text-muted-foreground">{k}</dt>
                    <dd className="text-right font-medium">{String(v)}</dd>
                  </div>
                ))}
              </dl>
            </div>
          )}
          <div className="border-t border-border pt-2 text-xs text-muted-foreground">
            id: <span className="font-mono">{node.id}</span>
          </div>
        </div>
      )}

      {edge && (
        <div className="space-y-3 text-sm">
          <Badge color="#fde047">{edge.name}</Badge>
          <div className="flex items-center gap-2 text-sm">
            <span className="font-semibold">{nodeName(edge.source)}</span>
            <span className="text-muted-foreground">→</span>
            <span className="font-semibold">{nodeName(edge.target)}</span>
          </div>
          {edge.fact && <p className="text-muted-foreground">{edge.fact}</p>}
          <div className="border-t border-border pt-2 text-xs text-muted-foreground">
            id: <span className="font-mono">{edge.id}</span>
          </div>
        </div>
      )}
    </div>
  );
}
