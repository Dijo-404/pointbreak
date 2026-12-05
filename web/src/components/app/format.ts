import type { RunScope } from "@/lib/types";

export const linkButton =
  "inline-flex items-center justify-center gap-2 rounded-lg border border-line bg-card px-4 py-2 text-sm font-medium text-ink transition-colors hover:border-line-strong hover:bg-surface-2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink";

export function formatPct(value: number | null | undefined) {
  return value == null || Number.isNaN(value) ? "—" : `${Math.round(value * 100)}%`;
}

export function formatInterval(interval: { lo: number; hi: number }) {
  return `${formatPct(interval.lo)} to ${formatPct(interval.hi)}`;
}

export function formatUsd(value: number | null | undefined) {
  if (value == null) return "—";
  if (value > 0 && value < 0.01) return "under $0.01";
  return `$${value.toFixed(2)}`;
}

export function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

export function scopeLabel(scope: RunScope) {
  return scope === "quick" ? "Quick, 12 tasks" : "Full, 80 tasks";
}
