import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

// Stable color per node label/type, used across the graph and chips.
const LABEL_COLORS: Record<string, string> = {
  Company: "#6366f1", // indigo
  Team: "#0ea5e9", // sky
  Employee: "#22c55e", // green
  Project: "#f59e0b", // amber
  Technology: "#a855f7", // purple
  Product: "#ec4899", // pink
  Entity: "#64748b", // slate
};

const PALETTE = [
  "#6366f1", "#0ea5e9", "#22c55e", "#f59e0b",
  "#a855f7", "#ec4899", "#14b8a6", "#ef4444",
];

export function colorForLabel(label: string | undefined): string {
  if (!label) return LABEL_COLORS.Entity;
  if (LABEL_COLORS[label]) return LABEL_COLORS[label];
  let hash = 0;
  for (let i = 0; i < label.length; i++) hash = (hash * 31 + label.charCodeAt(i)) | 0;
  return PALETTE[Math.abs(hash) % PALETTE.length];
}
