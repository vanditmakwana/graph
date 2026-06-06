"""Convert a graphify `graph.json` (NetworkX node-link export) into the
Graph AI Chat Explorer format and write it to the app's data file.

graphify nodes carry: id, label, file_type, source_file, source_location,
metadata, community. graphify edges ("links") carry: source, target, relation,
confidence, confidence_score, source_file.

We map:
  node.label      -> name
  node.file_type  -> labels[0]        (drives node color)
  community/meta  -> attributes
  link.relation   -> edge name
  source_file     -> edge fact

Because React Flow gets slow past ~1k nodes, by default we keep only the most
connected nodes (architectural hubs). Pass --max-nodes 0 to keep everything.

Usage:
  python scripts/from_graphify.py <path-to-graphify/graph.json>
  python scripts/from_graphify.py <in.json> --out data/graph.json --max-nodes 600
  python scripts/from_graphify.py <in.json> --max-nodes 0        # full graph
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path


def convert(inp: str, outp: str, max_nodes: int) -> dict:
    data = json.loads(Path(inp).read_text(encoding="utf-8"))
    raw_nodes = data.get("nodes", [])
    raw_links = data.get("links") or data.get("edges") or []

    # Degree = importance heuristic for which nodes to keep.
    deg: dict[str, int] = defaultdict(int)
    for l in raw_links:
        deg[l["source"]] += 1
        deg[l["target"]] += 1

    ranked = sorted(raw_nodes, key=lambda n: deg.get(n["id"], 0), reverse=True)
    truncated = bool(max_nodes) and len(ranked) > max_nodes
    kept = ranked[:max_nodes] if truncated else ranked
    keep_ids = {n["id"] for n in kept}

    nodes = []
    for n in kept:
        ft = str(n.get("file_type") or "Entity").capitalize()
        meta = n.get("metadata") or {}
        attrs = {
            "source_file": n.get("source_file"),
            "source_location": n.get("source_location"),
            "community": n.get("community"),
            "degree": deg.get(n["id"], 0),
        }
        attrs.update(meta)
        loc = f" {n.get('source_location')}" if n.get("source_location") else ""
        nodes.append({
            "id": n["id"],
            "name": n.get("label") or n["id"],
            "labels": [ft],
            "summary": f"{n.get('file_type', 'entity')} · {n.get('source_file', '')}{loc}".strip(),
            "attributes": {k: v for k, v in attrs.items() if v is not None},
            "created_at": None,
        })

    edges = []
    seen: set[str] = set()
    for l in raw_links:
        s, t = l["source"], l["target"]
        if s not in keep_ids or t not in keep_ids:
            continue
        rel = l.get("relation", "RELATED_TO")
        eid = f"{s}->{t}:{rel}"
        if eid in seen:
            continue
        seen.add(eid)
        conf = l.get("confidence", "")
        edges.append({
            "id": eid,
            "source": s,
            "target": t,
            "name": rel,
            "fact": f"{l.get('source_file', '')} ({conf})".strip(),
            "created_at": None,
        })

    payload = {
        "nodes": nodes,
        "edges": edges,
        "meta": {
            "source": inp,
            "truncated": truncated,
            "original_nodes": len(raw_nodes),
            "kept_nodes": len(nodes),
            "original_edges": len(raw_links),
            "kept_edges": len(edges),
        },
    }
    Path(outp).parent.mkdir(parents=True, exist_ok=True)
    Path(outp).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload["meta"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="path to graphify graph.json")
    ap.add_argument("--out", default="data/graph.json", help="output path (app format)")
    ap.add_argument("--max-nodes", type=int, default=600,
                    help="keep top-N nodes by degree; 0 = keep all")
    args = ap.parse_args()
    meta = convert(args.input, args.out, args.max_nodes)
    print(json.dumps(meta, indent=2))
