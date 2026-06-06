"use client";

import { useCallback, useRef, useState } from "react";
import { Upload, X, FileJson, FileSpreadsheet, Loader2, Download } from "lucide-react";

import { api } from "@/lib/api";
import type { GraphResponse } from "@/lib/types";
import { Button } from "@/components/ui/button";

interface UploadDialogProps {
  open: boolean;
  onClose: () => void;
  onLoaded: (graph: GraphResponse, sourceName: string) => void;
}

const SAMPLE_JSON = JSON.stringify(
  {
    nodes: [
      { id: "microsoft", name: "Microsoft", labels: ["Company"], summary: "Tech company" },
      { id: "azure_team", name: "Azure Team", labels: ["Team"], summary: "Cloud team" },
      { id: "alice", name: "Alice", labels: ["Employee"], summary: "Engineer" },
    ],
    edges: [
      { source: "microsoft", target: "azure_team", name: "HAS_TEAM" },
      { source: "azure_team", target: "alice", name: "EMPLOYS" },
    ],
  },
  null,
  2
);

const SAMPLE_CSV = `source,target,relation,source_type,target_type
Microsoft,Azure Team,HAS_TEAM,Company,Team
Azure Team,Alice,EMPLOYS,Team,Employee
Alice,Project X,WORKS_ON,Employee,Project`;

function download(filename: string, content: string, mime: string) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function UploadDialog({ open, onClose, onLoaded }: UploadDialogProps) {
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFile = useCallback(
    async (file: File) => {
      setError(null);
      setBusy(true);
      try {
        const graph = await api.upload(file);
        onLoaded(graph, file.name);
        onClose();
      } catch (e) {
        setError(e instanceof Error ? e.message : "Upload failed");
      } finally {
        setBusy(false);
      }
    },
    [onLoaded, onClose]
  );

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg rounded-xl border border-border bg-card p-5 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-3 flex items-center justify-between">
          <h2 className="flex items-center gap-2 text-base font-semibold">
            <Upload className="h-4 w-4 text-primary" /> Upload your graph
          </h2>
          <Button variant="ghost" size="icon" className="h-7 w-7" onClick={onClose}>
            <X className="h-4 w-4" />
          </Button>
        </div>

        {/* Drop zone */}
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            const f = e.dataTransfer.files?.[0];
            if (f) handleFile(f);
          }}
          onClick={() => inputRef.current?.click()}
          className={`flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed p-8 text-center transition-colors ${
            dragging ? "border-primary bg-primary/10" : "border-border hover:bg-accent/40"
          }`}
        >
          {busy ? (
            <>
              <Loader2 className="h-6 w-6 animate-spin text-primary" />
              <p className="text-sm text-muted-foreground">Parsing & loading…</p>
            </>
          ) : (
            <>
              <Upload className="h-6 w-6 text-muted-foreground" />
              <p className="text-sm font-medium">Drag & drop a file, or click to browse</p>
              <p className="text-xs text-muted-foreground">
                Accepts <code>.json</code> or <code>.csv</code>
              </p>
            </>
          )}
          <input
            ref={inputRef}
            type="file"
            accept=".json,.csv,application/json,text/csv"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) handleFile(f);
              e.target.value = "";
            }}
          />
        </div>

        {error && (
          <div className="mt-3 rounded-md border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-400">
            {error}
          </div>
        )}

        {/* Format help */}
        <div className="mt-4 space-y-2 text-xs text-muted-foreground">
          <p className="font-semibold text-foreground">Supported formats</p>
          <div className="flex items-start gap-2">
            <FileJson className="mt-0.5 h-4 w-4 shrink-0 text-sky-400" />
            <span>
              <b>JSON</b>: <code>{`{ "nodes": [{id,name,labels,summary}], "edges": [{source,target,name}] }`}</code>{" "}
              (also accepts NetworkX <code>{`{nodes, links}`}</code>)
            </span>
          </div>
          <div className="flex items-start gap-2">
            <FileSpreadsheet className="mt-0.5 h-4 w-4 shrink-0 text-green-400" />
            <span>
              <b>CSV</b> (edge list): columns <code>source,target,relation</code> (optional{" "}
              <code>source_type,target_type,fact</code>). Nodes are created automatically.
            </span>
          </div>
        </div>

        {/* Sample downloads */}
        <div className="mt-4 flex flex-wrap gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => download("sample-graph.json", SAMPLE_JSON, "application/json")}
          >
            <Download className="h-3.5 w-3.5" /> Sample JSON
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => download("sample-graph.csv", SAMPLE_CSV, "text/csv")}
          >
            <Download className="h-3.5 w-3.5" /> Sample CSV
          </Button>
        </div>
      </div>
    </div>
  );
}
