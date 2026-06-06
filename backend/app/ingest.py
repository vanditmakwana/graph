"""Parse an uploaded file (JSON or edge-list CSV) into nodes + edges.

JSON: any format the graph_store loader understands
      ({nodes, edges} or networkx {nodes, links}).
CSV : an edge list with flexible column names. Minimum: a source and a target
      column. Optional: relation, source/target type, fact. Nodes are created
      automatically from the unique source/target values.
"""
from __future__ import annotations

import csv
import io
import json

from .graph_store import _parse_payload

# Accepted column aliases (lower-cased, stripped).
_SRC = {"source", "src", "from", "source_id", "start", "head", "subject", "node1", "a"}
_TGT = {"target", "dst", "dest", "to", "target_id", "end", "tail", "object", "node2", "b"}
_REL = {"relation", "rel", "type", "edge", "edge_type", "label", "predicate", "name", "relationship"}
_SLAB = {"source_type", "source_label", "from_type", "src_type", "node1_type"}
_TLAB = {"target_type", "target_label", "to_type", "dst_type", "node2_type"}
_FACT = {"fact", "description", "summary", "note", "comment", "detail"}


def parse_csv(text: str) -> tuple[list[dict], list[dict]]:
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel  # default to comma

    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    if not reader.fieldnames:
        raise ValueError("CSV has no header row")

    cols = {(c or "").lower().strip(): c for c in reader.fieldnames}

    def find(cands: set[str]) -> str | None:
        for key, original in cols.items():
            if key in cands:
                return original
        return None

    src_c, tgt_c = find(_SRC), find(_TGT)
    if not src_c or not tgt_c:
        raise ValueError(
            "CSV needs a source and a target column "
            f"(e.g. source,target,relation). Found columns: {reader.fieldnames}"
        )
    rel_c, sl_c, tl_c, fact_c = find(_REL), find(_SLAB), find(_TLAB), find(_FACT)

    nodes: dict[str, dict] = {}

    def add_node(name: str, label: str | None) -> None:
        name = name.strip()
        if not name:
            return
        if name not in nodes:
            nodes[name] = {
                "id": name,
                "name": name,
                "labels": [label.strip() if label and label.strip() else "Entity"],
                "summary": "",
                "attributes": {},
                "created_at": None,
            }
        elif label and label.strip() and label.strip() not in nodes[name]["labels"]:
            nodes[name]["labels"].append(label.strip())

    edges: list[dict] = []
    for i, row in enumerate(reader):
        s = (row.get(src_c) or "").strip()
        t = (row.get(tgt_c) or "").strip()
        if not s or not t:
            continue
        add_node(s, row.get(sl_c) if sl_c else None)
        add_node(t, row.get(tl_c) if tl_c else None)
        rel = (row.get(rel_c) or "").strip() if rel_c else ""
        rel = rel or "RELATED_TO"
        fact = (row.get(fact_c) or "").strip() if fact_c else ""
        edges.append({
            "id": f"{s}->{t}:{rel}#{i}",
            "source": s,
            "target": t,
            "name": rel,
            "fact": fact,
            "created_at": None,
        })

    if not nodes:
        raise ValueError("No valid rows found in CSV")
    return list(nodes.values()), edges


def parse_upload(filename: str, content: bytes) -> tuple[list[dict], list[dict]]:
    text = content.decode("utf-8-sig", errors="replace")
    name = (filename or "").lower()

    if name.endswith(".json"):
        return _parse_payload(json.loads(text))
    if name.endswith(".csv"):
        return parse_csv(text)

    # Unknown extension — sniff: try JSON, then CSV.
    stripped = text.lstrip()
    if stripped.startswith("{") or stripped.startswith("["):
        return _parse_payload(json.loads(text))
    return parse_csv(text)
