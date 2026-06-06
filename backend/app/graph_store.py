"""Load a graph from disk (or generate a sample), keep it in NetworkX, and
expose conversions to the API format.

Supported input formats (auto-detected):
  1. Graphiti / generic export:   {"nodes": [...], "edges": [...]}
  2. NetworkX node-link JSON:      {"directed": ..., "nodes": [...], "links": [...]}
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import networkx as nx

from . import sample_data
from .config import settings


def _coerce_node(raw: dict) -> dict:
    """Normalise a raw node dict into our canonical node shape."""
    nid = str(raw.get("id") or raw.get("uuid") or raw.get("name"))
    name = str(raw.get("name") or raw.get("label") or nid)
    labels = raw.get("labels") or raw.get("types") or raw.get("group")
    if isinstance(labels, str):
        labels = [labels]
    elif not labels:
        labels = ["Entity"]
    return {
        "id": nid,
        "name": name,
        "labels": list(labels),
        "summary": raw.get("summary") or raw.get("description") or "",
        "attributes": raw.get("attributes") or raw.get("properties") or {},
        "created_at": raw.get("created_at"),
    }


def _coerce_edge(raw: dict) -> dict:
    eid = str(raw.get("id") or raw.get("uuid") or "")
    src = str(raw.get("source") or raw.get("source_node_uuid") or raw.get("from"))
    tgt = str(raw.get("target") or raw.get("target_node_uuid") or raw.get("to"))
    relation = raw.get("name") or raw.get("relation") or raw.get("type") or "RELATED_TO"
    if not eid:
        eid = f"{src}->{tgt}:{relation}"
    return {
        "id": eid,
        "source": src,
        "target": tgt,
        "name": relation,
        "fact": raw.get("fact") or raw.get("summary") or "",
        "created_at": raw.get("created_at"),
    }


def _parse_payload(payload: dict) -> tuple[list[dict], list[dict]]:
    if "links" in payload and "nodes" in payload:  # networkx node-link
        nodes = [_coerce_node(n) for n in payload["nodes"]]
        edges = [_coerce_edge(e) for e in payload["links"]]
        return nodes, edges
    nodes = [_coerce_node(n) for n in payload.get("nodes", [])]
    edges = [_coerce_edge(e) for e in payload.get("edges", [])]
    return nodes, edges


class GraphStore:
    """Holds the active graph and provides typed access."""

    def __init__(self) -> None:
        self.graph: nx.MultiDiGraph = nx.MultiDiGraph()
        self._nodes: dict[str, dict] = {}
        self._edges: dict[str, dict] = {}

    # ---- loading ----------------------------------------------------------

    def load(self) -> None:
        path = Path(settings.graph_file)
        if path.exists():
            payload = json.loads(path.read_text(encoding="utf-8"))
            nodes, edges = _parse_payload(payload)
        else:
            payload = sample_data.generate(settings.sample_size)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            nodes, edges = payload["nodes"], payload["edges"]
        self._build(nodes, edges)

    def _build(self, nodes: list[dict], edges: list[dict]) -> None:
        g = nx.MultiDiGraph()
        self._nodes = {}
        self._edges = {}
        for n in nodes:
            self._nodes[n["id"]] = n
            g.add_node(n["id"], **n)
        for e in edges:
            if e["source"] not in self._nodes or e["target"] not in self._nodes:
                continue  # skip dangling edges
            self._edges[e["id"]] = e
            g.add_edge(e["source"], e["target"], key=e["id"], **e)
        self.graph = g

    # ---- accessors --------------------------------------------------------

    @property
    def nodes(self) -> list[dict]:
        return list(self._nodes.values())

    @property
    def edges(self) -> list[dict]:
        return list(self._edges.values())

    def node(self, node_id: str) -> dict | None:
        return self._nodes.get(node_id)

    def edge(self, edge_id: str) -> dict | None:
        return self._edges.get(edge_id)

    def has_node(self, node_id: str) -> bool:
        return node_id in self._nodes

    def stats(self) -> dict[str, Any]:
        label_counts: dict[str, int] = {}
        for n in self._nodes.values():
            for lbl in n["labels"]:
                label_counts[lbl] = label_counts.get(lbl, 0) + 1
        relation_counts: dict[str, int] = {}
        for e in self._edges.values():
            relation_counts[e["name"]] = relation_counts.get(e["name"], 0) + 1
        return {
            "node_count": len(self._nodes),
            "edge_count": len(self._edges),
            "labels": label_counts,
            "relations": relation_counts,
        }

    # ---- mutation (uploads) ----------------------------------------------

    def set_graph(self, nodes: list[dict], edges: list[dict], persist: bool = True) -> None:
        """Replace the active graph (e.g. from an uploaded file)."""
        nodes = [_coerce_node(n) for n in nodes]
        edges = [_coerce_edge(e) for e in edges]
        self._build(nodes, edges)
        if persist:
            path = Path(settings.graph_file)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps({"nodes": self.nodes, "edges": self.edges}, ensure_ascii=False),
                encoding="utf-8",
            )

    def reset_sample(self) -> None:
        """Regenerate the built-in sample graph and make it active."""
        payload = sample_data.generate(settings.sample_size)
        path = Path(settings.graph_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        self._build(payload["nodes"], payload["edges"])


store = GraphStore()
