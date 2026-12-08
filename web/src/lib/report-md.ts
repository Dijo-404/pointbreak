export type MdBlock =
  | { kind: "h"; level: number; text: string }
  | { kind: "p"; text: string }
  | { kind: "ul"; items: string[] }
  | { kind: "table"; head: string[]; rows: string[][] };

const cells = (line: string) =>
  line
    .slice(1, -1)
    .split(/(?<!\\)\|/)
    .map((c) => c.trim().replace(/\\\|/g, "|"));

// Reads only the markdown that buildReport writes; anything else falls through as plain text.
export function parseMarkdown(md: string): MdBlock[] {
  return md
    .split(/\n{2,}/)
    .map((b) => b.trim())
    .filter(Boolean)
    .map((block): MdBlock => {
      const lines = block.split("\n");
      const h = /^(#{1,3}) (.*)$/.exec(block);
      if (h) return { kind: "h", level: h[1].length, text: h[2] };
      if (lines.every((l) => l.startsWith("- "))) return { kind: "ul", items: lines.map((l) => l.slice(2)) };
      if (lines.length >= 2 && lines.every((l) => l.startsWith("|") && l.endsWith("|"))) {
        const [head, , ...rows] = lines.map(cells);
        return { kind: "table", head, rows };
      }
      return { kind: "p", text: block };
    });
}
