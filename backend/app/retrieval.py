"""Graph retrieval: turn a natural-language question into a relevant subgraph.

Pipeline:
  1. Tokenise the question into keywords.
  2. Score every node by name/summary/attribute/label overlap.
  3. Take the top seed nodes.
  4. Expand a neighbourhood around the seeds (k-hop ego graph).
  5. Compute shortest paths between the strongest seeds.
  6. Return nodes, edges and explicit paths to highlight + a text context.
"""
from __future__ import annotations

import re
from itertools import combinations

import networkx as nx

from .graph_store import GraphStore

_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "to", "of", "in", "on", "and",
    "or", "for", "with", "who", "what", "which", "how", "does", "do", "did",
    "connected", "connection", "related", "between", "through", "via", "by",
    "show", "me", "tell", "about", "find", "list", "all", "from", "that", "this",
    "i", "you", "we", "they", "it", "be", "as", "at", "into", "any", "their",
}


def _tokens(text: str) -> list[str]:
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9+#.\-]*", text.lower())
    return [w for w in words if w not in _STOPWORDS and len(w) > 1]


def _node_text(node: dict) -> str:
    parts = [node["name"], node.get("summary", ""), " ".join(node.get("labels", []))]
    attrs = node.get("attributes") or {}
    parts.extend(str(v) for v in attrs.values())
    return " ".join(parts).lower()


def score_nodes(store: GraphStore, query: str, limit: int = 8) -> list[tuple[dict, float]]:
    qtokens = _tokens(query)
    if not qtokens:
        return []
    scored: list[tuple[dict, float]] = []
    for node in store.nodes:
        text = _node_text(node)
        name_lower = node["name"].lower()
        score = 0.0
        for tok in qtokens:
            if tok == name_lower:
                score += 6.0
            elif tok in name_lower:
                score += 3.0
            elif re.search(rf"\b{re.escape(tok)}\b", text):
                score += 1.5
            elif tok in text:
                score += 0.5
        # Bonus when the whole query phrase appears in the name.
        if query.lower().strip() in name_lower:
            score += 4.0
        if score > 0:
            scored.append((node, score))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]


def _paths_between(graph: nx.MultiDiGraph, seeds: list[str], max_paths: int = 6) -> list[list[str]]:
    """Shortest paths (on the undirected projection) between seed pairs."""
    undirected = graph.to_undirected(as_view=True)
    paths: list[list[str]] = []
    for a, b in combinations(seeds, 2):
        if a == b:
            continue
        try:
            p = nx.shortest_path(undirected, a, b)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            continue
        if 2 <= len(p) <= 7:
            paths.append(p)
        if len(paths) >= max_paths:
            break
    return paths


def _pick_edge(store: GraphStore, graph: nx.MultiDiGraph, u: str, v: str) -> dict | None:
    """Find an edge id connecting u and v in either direction."""
    if graph.has_edge(u, v):
        key = next(iter(graph[u][v]))
        return store.edge(key)
    if graph.has_edge(v, u):
        key = next(iter(graph[v][u]))
        return store.edge(key)
    return None


def retrieve(store: GraphStore, query: str, hops: int = 1, max_nodes: int = 60) -> dict:
    """Return the relevant subgraph for a query."""
    graph = store.graph
    scored = score_nodes(store, query)
    seed_ids = [n["id"] for n, _ in scored]

    node_ids: set[str] = set(seed_ids)
    edge_ids: set[str] = set()

    # Neighbourhood expansion around seeds.
    undirected = graph.to_undirected(as_view=True)
    for sid in seed_ids:
        if sid not in undirected:
            continue
        try:
            ego = nx.ego_graph(undirected, sid, radius=hops)
        except nx.NodeNotFound:
            continue
        for nid in ego.nodes:
            if len(node_ids) < max_nodes:
                node_ids.add(nid)

    # Shortest paths between strong seeds (these are the highlighted paths).
    strong = seed_ids[: min(4, len(seed_ids))]
    raw_paths = _paths_between(graph, strong)

    path_steps: list[list[dict]] = []
    for p in raw_paths:
        steps = []
        for u, v in zip(p, p[1:]):
            node_ids.add(u)
            node_ids.add(v)
            edge = _pick_edge(store, graph, u, v)
            if edge:
                edge_ids.add(edge["id"])
                steps.append({
                    "source": edge["source"],
                    "target": edge["target"],
                    "edge_id": edge["id"],
                    "relation": edge["name"],
                })
        if steps:
            path_steps.append(steps)

    # Collect edges fully inside the node set (so the subgraph is self-contained).
    for edge in store.edges:
        if edge["source"] in node_ids and edge["target"] in node_ids:
            edge_ids.add(edge["id"])

    nodes = [store.node(nid) for nid in node_ids if store.node(nid)]
    edges = [store.edge(eid) for eid in edge_ids if store.edge(eid)]

    return {
        "seed_ids": seed_ids,
        "nodes": nodes,
        "edges": edges,
        "paths": path_steps,
        "scored": scored,
    }


def build_context(store: GraphStore, retrieval: dict, max_chars: int = 6000) -> str:
    """Serialise the subgraph into compact text for the LLM."""
    lines: list[str] = []
    lines.append("# RELEVANT ENTITIES")
    for node in retrieval["nodes"][:40]:
        labels = "/".join(node.get("labels", []))
        summary = node.get("summary", "")
        attrs = node.get("attributes") or {}
        attr_str = ", ".join(f"{k}={v}" for k, v in attrs.items())
        line = f"- {node['name']} [{labels}]"
        if summary:
            line += f": {summary}"
        if attr_str:
            line += f" ({attr_str})"
        lines.append(line)

    lines.append("\n# RELATIONSHIPS (FACTS)")
    id_to_name = {n["id"]: n["name"] for n in retrieval["nodes"]}
    for edge in retrieval["edges"][:80]:
        s = id_to_name.get(edge["source"], edge["source"])
        t = id_to_name.get(edge["target"], edge["target"])
        fact = edge.get("fact") or f"{s} {edge['name']} {t}"
        lines.append(f"- ({s}) -[{edge['name']}]-> ({t}): {fact}")

    if retrieval["paths"]:
        lines.append("\n# CONNECTING PATHS")
        for i, steps in enumerate(retrieval["paths"], 1):
            chain = []
            for st in steps:
                s = id_to_name.get(st["source"], st["source"])
                t = id_to_name.get(st["target"], st["target"])
                chain.append(f"{s} -[{st['relation']}]-> {t}")
            lines.append(f"Path {i}: " + "  ".join(chain))

    text = "\n".join(lines)
    return text[:max_chars]
