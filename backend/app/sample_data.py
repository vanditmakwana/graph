"""Generate a realistic Graphiti-style sample knowledge graph.

The graph models a corporate tech ecosystem so that questions like
"Who is connected to Microsoft through engineering teams?" resolve to real
paths such as: Microsoft -> Engineering Team -> Employee -> Project.

Output format mirrors a Graphiti export: a list of entity nodes and a list of
relationship edges, each carrying a uuid, name, summary/fact and attributes.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone

# Deterministic pseudo-randomness (no Math.random / time-of-day dependence) so
# the sample graph is stable across runs.
_BASE_TS = datetime(2024, 1, 1, tzinfo=timezone.utc)


def _uid(*parts: str) -> str:
    raw = "::".join(parts)
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def _ts(offset_days: int) -> str:
    return (_BASE_TS + timedelta(days=offset_days)).isoformat()


def _rng(seed: str, mod: int) -> int:
    """Deterministic small integer from a seed string."""
    return int(hashlib.md5(seed.encode()).hexdigest(), 16) % mod


# ---- Hand-authored core entities -------------------------------------------

COMPANIES = [
    ("Microsoft", "Global technology company; cloud, OS, productivity and AI.", {"hq": "Redmond, WA", "founded": 1975, "ticker": "MSFT"}),
    ("OpenAI", "AI research and deployment company behind GPT models.", {"hq": "San Francisco, CA", "founded": 2015}),
    ("GitHub", "Developer platform for hosting and collaborating on code.", {"hq": "San Francisco, CA", "founded": 2008}),
    ("LinkedIn", "Professional networking platform.", {"hq": "Sunnyvale, CA", "founded": 2003}),
    ("NVIDIA", "GPU and accelerated-computing company.", {"hq": "Santa Clara, CA", "founded": 1993, "ticker": "NVDA"}),
    ("Google", "Search, cloud and AI company.", {"hq": "Mountain View, CA", "founded": 1998}),
]

# (company, team name, focus)
TEAMS = [
    ("Microsoft", "Azure Engineering Team", "Cloud infrastructure and platform services"),
    ("Microsoft", "Windows Engineering Team", "Operating system development"),
    ("Microsoft", "AI Platform Engineering Team", "Large-scale AI training and inference"),
    ("Microsoft", "Office Engineering Team", "Productivity applications"),
    ("OpenAI", "Model Training Team", "Foundation model pretraining"),
    ("OpenAI", "Applied Engineering Team", "Product and API engineering"),
    ("GitHub", "Copilot Engineering Team", "AI pair-programming features"),
    ("GitHub", "Actions Engineering Team", "CI/CD platform"),
    ("LinkedIn", "Feed Engineering Team", "Recommendation and ranking systems"),
    ("NVIDIA", "CUDA Engineering Team", "GPU compute libraries"),
    ("Google", "DeepMind Engineering Team", "AI research engineering"),
]

# (project, owning team, description)
PROJECTS = [
    ("Azure Kubernetes Service", "Azure Engineering Team", "Managed Kubernetes offering"),
    ("Azure OpenAI Service", "AI Platform Engineering Team", "Hosted OpenAI models on Azure"),
    ("Windows Copilot", "Windows Engineering Team", "AI assistant built into Windows"),
    ("Microsoft 365 Copilot", "Office Engineering Team", "AI in Word, Excel, Teams"),
    ("GPT-4 Training", "Model Training Team", "Training pipeline for GPT-4 class models"),
    ("OpenAI API", "Applied Engineering Team", "Public model API"),
    ("GitHub Copilot", "Copilot Engineering Team", "AI code completion"),
    ("GitHub Actions Runners", "Actions Engineering Team", "Hosted CI runners"),
    ("Feed Ranking v3", "Feed Engineering Team", "Next-gen feed ranking model"),
    ("cuDNN", "CUDA Engineering Team", "Deep neural network primitives"),
    ("Gemini Serving", "DeepMind Engineering Team", "Inference stack for Gemini"),
]

TECHNOLOGIES = [
    ("Kubernetes", "Container orchestration platform.", {"category": "infra"}),
    ("TypeScript", "Typed superset of JavaScript.", {"category": "language"}),
    ("Python", "General-purpose programming language popular in AI.", {"category": "language"}),
    ("PyTorch", "Deep learning framework.", {"category": "ml"}),
    ("CUDA", "Parallel computing platform for NVIDIA GPUs.", {"category": "gpu"}),
    ("Transformers", "Neural network architecture for sequence modeling.", {"category": "ml"}),
    ("Rust", "Systems programming language.", {"category": "language"}),
    ("React", "UI library for building web interfaces.", {"category": "frontend"}),
]

PRODUCTS = [
    ("Azure", "Microsoft", "Cloud computing platform"),
    ("Windows 11", "Microsoft", "Desktop operating system"),
    ("Microsoft Teams", "Microsoft", "Collaboration and chat product"),
    ("ChatGPT", "OpenAI", "Conversational AI product"),
    ("GitHub Enterprise", "GitHub", "Self-hosted developer platform"),
    ("LinkedIn Recruiter", "LinkedIn", "Hiring product"),
    ("DGX Systems", "NVIDIA", "AI supercomputing hardware"),
]

# Cross-company relationships that create interesting multi-hop paths.
PARTNERSHIPS = [
    ("Microsoft", "OpenAI", "INVESTS_IN", "Microsoft is a major investor and cloud partner of OpenAI."),
    ("Microsoft", "GitHub", "ACQUIRED", "Microsoft acquired GitHub in 2018."),
    ("Microsoft", "LinkedIn", "ACQUIRED", "Microsoft acquired LinkedIn in 2016."),
    ("OpenAI", "NVIDIA", "USES_HARDWARE_FROM", "OpenAI trains models on NVIDIA GPUs."),
    ("Microsoft", "NVIDIA", "PARTNERS_WITH", "Azure offers NVIDIA-powered GPU instances."),
    ("GitHub", "OpenAI", "COLLABORATES_WITH", "GitHub Copilot is built on OpenAI models."),
]

# First names / surnames to procedurally generate employees.
FIRST_NAMES = [
    "Aisha", "Liam", "Priya", "Noah", "Sofia", "Wei", "Maria", "Kenji",
    "Olivia", "Diego", "Fatima", "Lucas", "Ananya", "Ethan", "Yuki", "Hassan",
    "Chloe", "Arjun", "Emma", "Tariq", "Mia", "Ravi", "Zara", "Leo",
]
SURNAMES = [
    "Khan", "Smith", "Patel", "Garcia", "Chen", "Kim", "Nguyen", "Johnson",
    "Singh", "Lopez", "Ahmed", "Brown", "Sharma", "Wang", "Ali", "Martin",
]
ROLES = [
    "Software Engineer", "Senior Engineer", "Staff Engineer", "Engineering Manager",
    "ML Engineer", "Site Reliability Engineer", "Principal Engineer", "Tech Lead",
]


def generate(target_size: int = 250) -> dict:
    nodes: list[dict] = []
    edges: list[dict] = []
    seen_nodes: dict[str, str] = {}  # name -> id

    def add_node(name: str, label: str, summary: str, attrs: dict | None = None, day: int = 0) -> str:
        if name in seen_nodes:
            nid = seen_nodes[name]
            # Merge label if entity already exists under another type.
            for n in nodes:
                if n["id"] == nid and label not in n["labels"]:
                    n["labels"].append(label)
            return nid
        nid = _uid(label, name)
        seen_nodes[name] = nid
        nodes.append({
            "id": nid,
            "name": name,
            "labels": [label],
            "summary": summary,
            "attributes": attrs or {},
            "created_at": _ts(day),
        })
        return nid

    def add_edge(src: str, tgt: str, relation: str, fact: str, day: int = 0) -> None:
        eid = _uid("edge", src, tgt, relation)
        edges.append({
            "id": eid,
            "source": src,
            "target": tgt,
            "name": relation,
            "fact": fact,
            "created_at": _ts(day),
        })

    # Companies
    for i, (name, summary, attrs) in enumerate(COMPANIES):
        add_node(name, "Company", summary, attrs, day=i)

    # Products
    for name, company, summary in PRODUCTS:
        pid = add_node(name, "Product", summary, {}, day=5)
        add_edge(seen_nodes[company], pid, "PRODUCES", f"{company} produces {name}.")

    # Teams
    for company, team, focus in TEAMS:
        tid = add_node(team, "Team", focus, {"focus": focus}, day=10)
        add_edge(seen_nodes[company], tid, "HAS_TEAM", f"{team} is an engineering team within {company}.")

    # Technologies
    for name, summary, attrs in TECHNOLOGIES:
        add_node(name, "Technology", summary, attrs, day=15)

    # Projects (owned by teams, using technologies)
    tech_names = [t[0] for t in TECHNOLOGIES]
    for idx, (proj, team, desc) in enumerate(PROJECTS):
        pid = add_node(proj, "Project", desc, {}, day=20 + idx)
        add_edge(seen_nodes[team], pid, "WORKS_ON", f"{team} works on {proj}.")
        # Attach 2 technologies deterministically.
        t1 = tech_names[_rng(proj + "a", len(tech_names))]
        t2 = tech_names[_rng(proj + "b", len(tech_names))]
        for t in {t1, t2}:
            add_edge(pid, seen_nodes[t], "USES", f"{proj} uses {t}.")

    # Partnerships / acquisitions
    for src, tgt, rel, fact in PARTNERSHIPS:
        add_edge(seen_nodes[src], seen_nodes[tgt], rel, fact)

    # Procedurally generate employees until we hit the target size.
    team_names = [t[1] for t in TEAMS]
    proj_names = [p[0] for p in PROJECTS]
    emp_index = 0
    while len(nodes) < target_size:
        fn = FIRST_NAMES[_rng(f"f{emp_index}", len(FIRST_NAMES))]
        sn = SURNAMES[_rng(f"s{emp_index}", len(SURNAMES))]
        role = ROLES[_rng(f"r{emp_index}", len(ROLES))]
        name = f"{fn} {sn} #{emp_index}"
        eid = add_node(name, "Employee", f"{role} working in tech.", {"role": role}, day=40 + emp_index)

        # Belongs to a team.
        team = team_names[_rng(f"t{emp_index}", len(team_names))]
        add_edge(seen_nodes[team], eid, "EMPLOYS", f"{name} is a {role} on the {team}.")

        # Works on 1-2 projects.
        for k in range(1 + _rng(f"pc{emp_index}", 2)):
            proj = proj_names[_rng(f"p{emp_index}-{k}", len(proj_names))]
            add_edge(eid, seen_nodes[proj], "CONTRIBUTES_TO", f"{name} contributes to {proj}.")

        # Some employees know each other (collaboration edges).
        if emp_index > 0 and _rng(f"k{emp_index}", 3) == 0:
            other_idx = _rng(f"ko{emp_index}", emp_index)
            other_name = None
            for n in nodes:
                if "Employee" in n["labels"] and n["name"].endswith(f"#{other_idx}"):
                    other_name = n["id"]
                    break
            if other_name:
                add_edge(eid, other_name, "COLLABORATES_WITH", f"{name} collaborates with a colleague.")

        emp_index += 1

    return {
        "nodes": nodes,
        "edges": edges,
        "meta": {
            "generator": "sample_data.generate",
            "format": "graphiti-export",
            "node_count": len(nodes),
            "edge_count": len(edges),
        },
    }
