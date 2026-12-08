import "server-only";
import results from "@/data/results.json";
import { interval, TIERS } from "@/lib/summary";
import { adminClient } from "@/lib/supabase/admin";
import type { Interval, RunScope, Tier } from "@/lib/types";

export interface BoardRun {
  id: string;
  name: string;
  modelId: string;
  scope: RunScope;
  finishedAt: string | null;
  n: number;
  overall: Interval;
  tiers: Record<Tier, Interval>;
}

export interface BoardRef {
  alias: string;
  label: string;
  modelId: string;
  pointbreak: { value: number; lo: number; hi: number };
  holdout: { p: number; lo: number; hi: number; n: number };
}

interface Row {
  run_id: string;
  name: string;
  model_id: string;
  scope: RunScope;
  finished_at: string | null;
  tier: Tier;
  n: number;
  k: number;
}

export async function getBoard(sort: "overall" | "frontier"): Promise<BoardRun[]> {
  // shortcut: PostgREST returns at most 1000 rows (about 330 runs), page the view when that is not enough
  const { data, error } = await adminClient()
    .from("public_leaderboard")
    .select("run_id, name, model_id, scope, finished_at, tier, n, k")
    .order("finished_at", { ascending: false });
  if (error) throw new Error(`Could not load the leaderboard: ${error.message}`);

  const byRun = new Map<string, Row[]>();
  for (const row of (data ?? []) as Row[]) byRun.set(row.run_id, [...(byRun.get(row.run_id) ?? []), row]);

  const runs = [...byRun.values()].map((rows): BoardRun => {
    const part = (tier: Tier) => rows.find((r) => r.tier === tier);
    const n = rows.reduce((s, r) => s + r.n, 0);
    const k = rows.reduce((s, r) => s + r.k, 0);
    const { name, model_id, scope, finished_at } = rows[0];
    return {
      id: rows[0].run_id,
      name,
      modelId: model_id,
      scope,
      finishedAt: finished_at,
      n,
      overall: interval(k, n),
      tiers: Object.fromEntries(TIERS.map((tier) => [tier, interval(part(tier)?.k ?? 0, part(tier)?.n ?? 0)])) as Record<Tier, Interval>,
    };
  });

  const score = (r: BoardRun) => (sort === "frontier" ? r.tiers.frontier : r.overall);
  return runs.sort((a, b) => score(b).p - score(a).p || score(b).n - score(a).n);
}

export function getRefs(): BoardRef[] {
  return results.comparison.rows.map((r) => ({
    alias: r.alias,
    label: r.label,
    modelId: r.pinned_id,
    pointbreak: { value: r.primary_pointbreak.natural, lo: r.primary_pointbreak.natural_ci95[0], hi: r.primary_pointbreak.natural_ci95[1] },
    holdout: { p: r.shared_holdout.accuracy, lo: r.shared_holdout.wilson95[0], hi: r.shared_holdout.wilson95[1], n: r.shared_holdout.n },
  }));
}
