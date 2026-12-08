import { toCsv } from "@/components/data/download";
import type { RunResult } from "@/lib/types";

const HEAD = [
  "task_id",
  "tier",
  "twin_of",
  "correct",
  "parse_fail",
  "parsed",
  "cost_usd",
  "latency_ms",
  "prompt_tokens",
  "completion_tokens",
];

export function resultsCsv(rows: RunResult[]) {
  return toCsv([
    HEAD,
    ...rows.map((r) => [
      r.task_id,
      r.tier,
      r.twin_of,
      String(r.correct),
      String(r.parse_fail),
      r.parsed?.join(" ") ?? null,
      r.cost_usd,
      r.latency_ms,
      r.prompt_tokens,
      r.completion_tokens,
    ]),
  ]);
}
