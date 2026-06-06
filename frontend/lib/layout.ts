import type { GraphNode } from "./types";

/**
 * Deterministic clustered layout: group nodes by their primary label, place each
 * cluster around a circle, and arrange nodes within a cluster in a grid.
 *
 * Spacing is adaptive and compact — the circle radius is derived from how much
 * room each cluster actually needs (so small graphs stay tight and you don't
 * have to zoom in repeatedly to reach a node), while large graphs still spread
 * enough to avoid overlap.
 */
export function computeLayout(nodes: GraphNode[]): Record<string, { x: number; y: number }> {
  const byLabel = new Map<string, GraphNode[]>();
  for (const n of nodes) {
    const label = n.labels[0] || "Entity";
    if (!byLabel.has(label)) byLabel.set(label, []);
    byLabel.get(label)!.push(n);
  }

  const labels = Array.from(byLabel.keys()).sort();
  const positions: Record<string, { x: number; y: number }> = {};

  const CELL = 90; // distance between nodes within a cluster

  // Largest cluster decides how wide a single cluster's grid gets.
  const maxClusterNodes = Math.max(1, ...labels.map((l) => byLabel.get(l)!.length));
  const maxCols = Math.max(1, Math.ceil(Math.sqrt(maxClusterNodes)));
  const clusterFootprint = maxCols * CELL;

  // Pick a circle radius just big enough that clusters don't collide.
  const perClusterArc = clusterFootprint + 140;
  const clusterRadius =
    labels.length <= 1
      ? 0
      : Math.max(300, (labels.length * perClusterArc) / (2 * Math.PI));

  labels.forEach((label, li) => {
    const group = byLabel.get(label)!;
    const angle = (li / labels.length) * Math.PI * 2;
    const cx = Math.cos(angle) * clusterRadius;
    const cy = Math.sin(angle) * clusterRadius;

    const cols = Math.max(1, Math.ceil(Math.sqrt(group.length)));
    const rows = Math.ceil(group.length / cols);
    group.forEach((node, idx) => {
      const row = Math.floor(idx / cols);
      const col = idx % cols;
      const offsetX = (col - (cols - 1) / 2) * CELL;
      const offsetY = (row - (rows - 1) / 2) * CELL;
      positions[node.id] = { x: cx + offsetX, y: cy + offsetY };
    });
  });

  return positions;
}
