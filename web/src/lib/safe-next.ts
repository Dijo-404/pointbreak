const DEFAULT = "/app";
const BASE = "http://localhost";

export function safeNext(value: unknown): string {
  if (typeof value !== "string" || value.length > 512) return DEFAULT;
  if (!value.startsWith("/") || /^\/[/\\]/.test(value) || /[\u0000-\u001f\u007f\s\\]/.test(value)) return DEFAULT;
  if (/(^|\/)\.{1,2}(\/|$|\?|#)|%2e|%2f|%5c/i.test(value)) return DEFAULT;
  try {
    const url = new URL(value, BASE);
    const out = url.pathname + url.search + url.hash;
    if (url.origin !== BASE || /^\/[/\\]/.test(out)) return DEFAULT;
    return out;
  } catch {
    return DEFAULT;
  }
}
