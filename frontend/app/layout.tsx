import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Graph AI Chat Explorer",
  description: "Chat with a Graphiti knowledge graph and explore it visually.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased">{children}</body>
    </html>
  );
}
