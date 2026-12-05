const DEFAULT = "/app";
const BASE = "http://localhost";

export function safeNext(value: unknown): string {
  if (typeof value !== "string" || value.length > 512) return DEFAULT;
  if (!value.startsWith("/") || /^\/[/\\]/.test(value) || /[\u0000-\u001f\u007f\s\\]/.test(value)) return DEFAULT;
  try {
    const url = new URL(value, BASE);
    if (url.origin !== BASE) return DEFAULT;
    return url.pathname + url.search + url.hash;
  } catch {
    return DEFAULT;
  }
}
