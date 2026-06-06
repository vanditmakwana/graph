"""Pydantic schemas shared across the API."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class Node(BaseModel):
    id: str
    name: str
    labels: list[str] = Field(default_factory=list)
    summary: str = ""
    attributes: dict[str, Any] = Field(default_factory=dict)
    created_at: str | None = None


class Edge(BaseModel):
    id: str
    source: str
    target: str
    name: str = "RELATED_TO"
    fact: str = ""
    created_at: str | None = None


class GraphResponse(BaseModel):
    nodes: list[Node]
    edges: list[Edge]
    stats: dict[str, Any] = Field(default_factory=dict)


class SearchResult(BaseModel):
    node: Node
    score: float


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]


class ChatRequest(BaseModel):
    message: str
    history: list[dict[str, str]] = Field(default_factory=list)


class PathStep(BaseModel):
    source: str
    target: str
    edge_id: str
    relation: str


class ChatResponse(BaseModel):
    answer: str
    relevant_nodes: list[str] = Field(default_factory=list)
    relevant_edges: list[str] = Field(default_factory=list)
    paths: list[list[PathStep]] = Field(default_factory=list)
    used_llm: bool = True
    context_preview: str = ""
