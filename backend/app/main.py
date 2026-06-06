"""FastAPI application wiring graph loading, search and the chat engine."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from . import chat_engine, ingest
from .config import settings
from .graph_store import store
from .models import (
    ChatRequest,
    ChatResponse,
    Edge,
    GraphResponse,
    Node,
    SearchResponse,
    SearchResult,
)
from .retrieval import score_nodes


@asynccontextmanager
async def lifespan(app: FastAPI):
    store.load()
    yield


app = FastAPI(title="Graph AI Chat Explorer", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "llm_enabled": settings.llm_enabled,
        "model": settings.llm_model,
        "graph": store.stats(),
    }


@app.get("/api/graph", response_model=GraphResponse)
def get_graph() -> GraphResponse:
    return GraphResponse(
        nodes=[Node(**n) for n in store.nodes],
        edges=[Edge(**e) for e in store.edges],
        stats=store.stats(),
    )


@app.get("/api/node/{node_id}", response_model=Node)
def get_node(node_id: str) -> Node:
    node = store.node(node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    return Node(**node)


@app.get("/api/edge/{edge_id}", response_model=Edge)
def get_edge(edge_id: str) -> Edge:
    edge = store.edge(edge_id)
    if not edge:
        raise HTTPException(status_code=404, detail="Edge not found")
    return Edge(**edge)


@app.get("/api/search", response_model=SearchResponse)
def search(q: str, limit: int = 10) -> SearchResponse:
    scored = score_nodes(store, q, limit=limit)
    return SearchResponse(
        query=q,
        results=[SearchResult(node=Node(**n), score=s) for n, s in scored],
    )


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Empty message")
    return chat_engine.answer_question(store, req.message, req.history)


def _graph_payload() -> GraphResponse:
    return GraphResponse(
        nodes=[Node(**n) for n in store.nodes],
        edges=[Edge(**e) for e in store.edges],
        stats=store.stats(),
    )


@app.post("/api/upload", response_model=GraphResponse)
async def upload(file: UploadFile = File(...)) -> GraphResponse:
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file")
    try:
        nodes, edges = ingest.parse_upload(file.filename or "upload", content)
    except Exception as exc:  # noqa: BLE001 - report parse errors to the user
        raise HTTPException(status_code=400, detail=f"Could not parse file: {exc}")
    if not nodes:
        raise HTTPException(status_code=400, detail="No nodes found in the file")
    store.set_graph(nodes, edges, persist=True)
    return _graph_payload()


@app.post("/api/reset", response_model=GraphResponse)
def reset() -> GraphResponse:
    store.reset_sample()
    return _graph_payload()
