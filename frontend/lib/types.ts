export interface GraphNode {
  id: string;
  name: string;
  labels: string[];
  summary: string;
  attributes: Record<string, unknown>;
  created_at: string | null;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  name: string;
  fact: string;
  created_at: string | null;
}

export interface GraphStats {
  node_count: number;
  edge_count: number;
  labels: Record<string, number>;
  relations: Record<string, number>;
}

export interface GraphResponse {
  nodes: GraphNode[];
  edges: GraphEdge[];
  stats: GraphStats;
}

export interface PathStep {
  source: string;
  target: string;
  edge_id: string;
  relation: string;
}

export interface ChatResponse {
  answer: string;
  relevant_nodes: string[];
  relevant_edges: string[];
  paths: PathStep[][];
  used_llm: boolean;
  context_preview: string;
}

export interface SearchResult {
  node: GraphNode;
  score: number;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  response?: ChatResponse;
}

// Highlight payload pushed from chat -> graph.
export interface Highlight {
  nodes: string[];
  edges: string[];
  paths: PathStep[][];
}
