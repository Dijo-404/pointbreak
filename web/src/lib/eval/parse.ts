const ANSWER_RE = /ANSWER:\s*(NONE|F\d+(?:\s*,\s*F\d+)*)\s*$/gim;

export function parse(text: string): string[] | null {
  const found = [...text.matchAll(ANSWER_RE)];
  if (found.length === 0) return null;
  const last = found[found.length - 1][1].toUpperCase();
  if (last === "NONE") return [];
  return [...new Set(last.split(",").map((s) => s.trim()))].sort();
}

export function score(parsed: string[] | null, answer: string[]): { exact: boolean; jaccard: number } {
  if (parsed === null) return { exact: false, jaccard: 0 };
  const got = new Set(parsed);
  const want = new Set(answer);
  const shared = [...got].filter((x) => want.has(x)).length;
  const union = new Set([...got, ...want]).size;
  return { exact: got.size === want.size && shared === got.size, jaccard: union ? shared / union : 1 };
}
