# Graph AI Chat Explorer

Chat with a **Graphiti knowledge graph** in natural language and explore it
visually side-by-side. The AI analyzes the graph structure (nodes, relationships,
paths, metadata), answers your question, and the graph panel automatically
**highlights the referenced nodes, edges, and traversal paths**.

```
┌───────────────────────────┬────────────────────────────────────┐
│  💬  Chat (ChatGPT-style)  │  🕸️  Interactive graph (React Flow) │
│  - ask in plain English    │  - all nodes & edges               │
│  - AI reasons over graph   │  - zoom / pan / minimap / search   │
│  - shows entities + paths  │  - click node/edge → details       │
│  - chips re-focus the graph│  - animated highlighted paths      │
└───────────────────────────┴────────────────────────────────────┘
```

## Architecture

| Layer | Stack |
|-------|-------|
| **Backend** | Python · FastAPI · NetworkX · LangChain · OpenRouter (OpenAI-compatible) |
| **Frontend** | Next.js 15 · TypeScript · Tailwind CSS · React Flow · shadcn-style UI |
| **Reasoning** | Hybrid: NetworkX does relevant-node search, shortest paths & subgraph extraction → LLM writes the answer from that context |

The backend loads a Graphiti-style graph file. If none is found it **auto-generates
a realistic sample knowledge graph** (a tech-corporate ecosystem: Companies →
Teams → Employees → Projects → Technologies/Products) so the app runs end-to-end
immediately.

---

## Quick start

### 1. Backend (port 8000)

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --prefer-binary -r requirements.txt

# configure (optional but needed for natural-language answers)
copy .env.example .env
#   -> edit .env and set OPENROUTER_API_KEY

.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

> Without an API key the app still works in **heuristic mode**: it returns the
> matched entities and the connecting paths (only the polished natural-language
> phrasing requires the LLM).

### 2. Frontend (port 3000)

```powershell
cd frontend
npm install
copy .env.local.example .env.local   # NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev
```

Open <http://localhost:3000>.

---

## Uploading your own graph (no files to edit)

Click **Upload graph** in the top bar and drop a `.json` or `.csv` file — the
graph re-renders instantly on the right and the chat starts answering over it.
The uploaded graph is saved to `backend/data/graph.json` (survives restarts);
hit **Sample** to go back to the built-in demo graph.

**JSON**
```json
{
  "nodes": [{ "id": "microsoft", "name": "Microsoft", "labels": ["Company"], "summary": "..." }],
  "edges": [{ "source": "microsoft", "target": "azure_team", "name": "HAS_TEAM" }]
}
```
(NetworkX `{nodes, links}` exports are also accepted.)

**CSV — edge list** (nodes are created automatically from `source`/`target`):
```csv
source,target,relation,source_type,target_type
Microsoft,Azure Team,HAS_TEAM,Company,Team
Azure Team,Alice,EMPLOYS,Team,Employee
```
Column names are flexible (`from`/`to`/`type`, `src`/`dst`, `;`-delimited, etc.).
`source_type`/`target_type`/`fact` columns are optional. Sample JSON/CSV files are
downloadable from inside the upload dialog.

API: `POST /api/upload` (multipart `file`) · `POST /api/reset`.

## Using your own Graphiti graph

Put your export at the path set by `GRAPH_FILE` (default `backend/data/graph.json`).
The loader auto-detects these formats:

1. **Graphiti / generic export** — `{ "nodes": [...], "edges": [...] }`
2. **NetworkX node-link JSON** — `{ "nodes": [...], "links": [...] }`

Per-node fields recognised: `id`/`uuid`, `name`, `labels`/`types`, `summary`/`description`,
`attributes`/`properties`, `created_at`.
Per-edge fields: `id`/`uuid`, `source`/`source_node_uuid`, `target`/`target_node_uuid`,
`name`/`relation`/`type`, `fact`.

Delete `backend/data/graph.json` to regenerate the sample. Control sample size
with `SAMPLE_SIZE` in `.env`.

---

## Configuration (`backend/.env`)

| Variable | Default | Purpose |
|----------|---------|---------|
| `OPENROUTER_API_KEY` | _(empty)_ | OpenRouter key. Empty → heuristic mode. |
| `OPENAI_BASE_URL` | `https://openrouter.ai/api/v1` | OpenAI-compatible endpoint (use `https://api.openai.com/v1` for OpenAI). |
| `LLM_MODEL` | `openai/gpt-4o-mini` | Any OpenRouter model id. |
| `GRAPH_FILE` | `data/graph.json` | Path to graph export. |
| `SAMPLE_SIZE` | `250` | Nodes in the generated sample. |
| `CORS_ORIGINS` | `http://localhost:3000` | Allowed frontend origins. |

---

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Status, LLM enabled?, graph stats |
| `GET` | `/api/graph` | All nodes + edges + stats |
| `GET` | `/api/node/{id}` | Single node |
| `GET` | `/api/edge/{id}` | Single edge |
| `GET` | `/api/search?q=` | Node search (scored) |
| `POST` | `/api/chat` | `{message, history}` → `{answer, relevant_nodes, relevant_edges, paths}` |

### Chat flow

1. Tokenise the question and **score every node** (name / summary / labels / attributes).
2. Take top seed nodes and **expand a k-hop neighbourhood** (NetworkX ego graph).
3. Compute **shortest paths** between the strongest seeds (these become the animated highlight).
4. Extract the self-contained **subgraph** and serialise it as compact text context.
5. Send context + question to the **LLM** (or fall back to a deterministic summary).
6. Return the answer plus node/edge ids and paths for the frontend to highlight.

---

## Project layout

```
graph/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI app + routes
│   │   ├── config.py        # env settings
│   │   ├── models.py        # Pydantic schemas
│   │   ├── graph_store.py   # load file → NetworkX, format conversion
│   │   ├── sample_data.py   # sample graph generator
│   │   ├── retrieval.py     # node scoring, paths, subgraph, context
│   │   └── chat_engine.py   # LangChain + OpenRouter (+ fallback)
│   ├── data/graph.json      # generated on first run
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── app/                 # layout, page (split view), globals.css
    ├── components/
    │   ├── chat/ChatPanel.tsx
    │   ├── graph/GraphPanel.tsx     # React Flow canvas
    │   ├── graph/DetailsPanel.tsx   # node/edge details
    │   └── ui/                      # button, input, badge
    └── lib/                 # api client, types, layout, utils
```

## Notes

- Built and verified on **Python 3.14** — `requirements.txt` uses version ranges
  (not hard pins) so pip picks releases with prebuilt wheels for your interpreter.
  `--prefer-binary` avoids source builds (no Rust toolchain needed).
- React Flow renders the full graph; for very large graphs (10k+ nodes) consider
  enabling the search/highlight-driven view or server-side neighbourhood windowing.
