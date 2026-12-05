import { referenceFor } from "@/lib/bench";
import { mcnemarExact, wilson } from "@/lib/eval/stats";
import type { Interval, ReviewRow, Run, RunSummary, Tier, TierSummary, TwinSummary } from "@/lib/types";

export const TIERS: Tier[] = ["easy", "frontier", "beyond"];

export function interval(k: number, n: number): Interval {
  const [lo, hi] = wilson(k, n);
  return { p: n ? k / n : 0, lo, hi, k, n };
}

function median(xs: number[]): number | null {
  if (xs.length === 0) return null;
  const s = [...xs].sort((a, b) => a - b);
  const mid = Math.floor(s.length / 2);
  return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
}

export function summarizeRun(run: Run, rows: ReviewRow[]): RunSummary {
  const main = rows.filter((r) => r.twin_of === null);
  const mainById = new Map(main.map((r) => [r.task_id, r]));

  const tiers: TierSummary[] = TIERS.map((tier) => {
    const inTier = main.filter((r) => r.tier === tier);
    const k = inTier.filter((r) => r.correct).length;
    const ref = referenceFor(tier);
    return {
      tier,
      n: inTier.length,
      correct: k,
      acc: interval(k, inTier.length),
      refHaiku: ref.haiku,
      refLuna: ref.luna,
      parseFails: inTier.filter((r) => r.parse_fail).length,
    };
  });

  const pairs = rows.flatMap((t): Array<[ReviewRow, ReviewRow]> => {
    const m = t.twin_of === null ? undefined : mainById.get(t.twin_of);
    return m ? [[m, t]] : [];
  });
  const count = (f: (m: ReviewRow, t: ReviewRow) => boolean) => pairs.filter(([m, t]) => f(m, t)).length;
  let twins: TwinSummary | null = null;
  if (pairs.length > 0) {
    const mainOnly = count((m, t) => m.correct && !t.correct);
    const twinOnly = count((m, t) => !m.correct && t.correct);
    twins = {
      pairs: pairs.length,
      bothRight: count((m, t) => m.correct && t.correct),
      bothWrong: count((m, t) => !m.correct && !t.correct),
      mainOnly,
      twinOnly,
      mcnemarP: mcnemarExact(mainOnly, twinOnly),
    };
  }

  const correct = main.filter((r) => r.correct).length;
  const latencies = rows.map((r) => r.latency_ms).filter((x): x is number => x !== null);
  const total = (f: (r: ReviewRow) => number | null) => rows.reduce((s, r) => s + (f(r) ?? 0), 0);
  const [easy, frontier, beyond] = tiers;

  return {
    n: main.length,
    correct,
    overall: interval(correct, main.length),
    tiers,
    twins,
    parseFails: rows.filter((r) => r.parse_fail).length,
    errors: rows.filter((r) => r.error !== null).length,
    costUsd: Number(run.spent_usd),
    promptTokens: total((r) => r.prompt_tokens),
    completionTokens: total((r) => r.completion_tokens),
    medianLatencyMs: median(latencies),
    tierOrderOk: tiers.some((t) => t.n === 0) ? null : easy.acc.p >= frontier.acc.p && frontier.acc.p >= beyond.acc.p,
  };
}
