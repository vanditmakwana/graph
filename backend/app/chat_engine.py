"""Chat engine: combine retrieved graph context with an LLM (via OpenRouter).

If no API key is configured the engine still returns a useful, deterministic
answer summarising the retrieved subgraph, so the app works end-to-end without
credentials (only the natural-language phrasing differs).
"""
from __future__ import annotations

from .config import settings
from .graph_store import GraphStore
from .models import ChatResponse, PathStep
from . import retrieval as retr

SYSTEM_PROMPT = """You are a knowledge-graph analyst. You answer questions using ONLY the \
graph context provided (entities, relationships/facts, and connecting paths extracted from a \
Graphiti knowledge graph).

Rules:
- Reason over the entities, their relationships, and the connecting paths.
- When a path is given, explain the chain of connections (e.g. A -> Team -> Employee -> Project).
- Be concise and concrete. Reference entities by name.
- If the context does not contain the answer, say what IS connected and what is missing.
- Do not invent entities or relationships that are not in the context."""


def _llm_answer(question: str, context: str, history: list[dict]) -> str:
    from langchain_openai import ChatOpenAI
    from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

    llm = ChatOpenAI(
        model=settings.llm_model,
        api_key=settings.openrouter_api_key,
        base_url=settings.openai_base_url,
        temperature=0.2,
        default_headers={
            "HTTP-Referer": settings.openrouter_site_url,
            "X-Title": settings.openrouter_app_name,
        },
    )

    messages = [SystemMessage(content=SYSTEM_PROMPT)]
    for turn in history[-6:]:
        role = turn.get("role")
        content = turn.get("content", "")
        if role == "user":
            messages.append(HumanMessage(content=content))
        elif role == "assistant":
            messages.append(AIMessage(content=content))
    messages.append(HumanMessage(
        content=f"GRAPH CONTEXT:\n{context}\n\nQUESTION: {question}"
    ))

    resp = llm.invoke(messages)
    return resp.content if isinstance(resp.content, str) else str(resp.content)


def _fallback_answer(question: str, retrieval: dict) -> str:
    """Deterministic answer when no LLM key is configured."""
    nodes = retrieval["nodes"]
    paths = retrieval["paths"]
    id_to_name = {n["id"]: n["name"] for n in nodes}

    if not nodes:
        return ("I couldn't find entities in the graph matching your question. "
                "Try mentioning a specific node name (e.g. a company, team, project or person).")

    seeds = [id_to_name.get(s) for s in retrieval["seed_ids"][:5] if id_to_name.get(s)]
    lines = []
    if seeds:
        lines.append(f"Top matches in the graph: {', '.join(seeds)}.")

    if paths:
        lines.append("\nConnecting paths I found:")
        for steps in paths[:4]:
            chain = []
            for st in steps:
                s = id_to_name.get(st["source"], st["source"])
                t = id_to_name.get(st["target"], st["target"])
                chain.append(f"{s} —[{st['relation']}]→ {t}")
            lines.append("  • " + "  ".join(chain))
    else:
        lines.append(f"\nFound {len(nodes)} related entities and "
                     f"{len(retrieval['edges'])} relationships in the surrounding subgraph.")

    lines.append("\n(Set OPENROUTER_API_KEY in backend/.env for full natural-language answers.)")
    return "\n".join(lines)


def answer_question(store: GraphStore, question: str, history: list[dict]) -> ChatResponse:
    retrieval = retr.retrieve(store, question)
    context = retr.build_context(store, retrieval)

    used_llm = settings.llm_enabled
    if used_llm:
        try:
            answer = _llm_answer(question, context, history)
        except Exception as exc:  # noqa: BLE001 - surface LLM errors gracefully
            answer = (f"(LLM error: {exc})\n\n" + _fallback_answer(question, retrieval))
            used_llm = False
    else:
        answer = _fallback_answer(question, retrieval)

    paths = [
        [PathStep(**step) for step in steps]
        for steps in retrieval["paths"]
    ]

    return ChatResponse(
        answer=answer,
        relevant_nodes=[n["id"] for n in retrieval["nodes"]],
        relevant_edges=[e["id"] for e in retrieval["edges"]],
        paths=paths,
        used_llm=used_llm,
        context_preview=context[:1500],
    )
