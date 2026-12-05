import "server-only";
import raw from "@/data/benchmark.server.json";
import type { BenchTask, ModelAlias, RunScope, Tier } from "@/lib/types";

const TIERS: Tier[] = ["easy", "frontier", "beyond"];
const tasks = raw as unknown as BenchTask[];
const byId = new Map(tasks.map((t) => [t.id, t]));

const byIdAsc = (a: BenchTask, b: BenchTask) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
const mainOf = (tier: Tier) => tasks.filter((t) => t.twinOf === null && t.tier === tier).sort(byIdAsc);

export function allTasks(): BenchTask[] {
  return tasks;
}

export function getTask(id: string): BenchTask | undefined {
  return byId.get(id);
}

export function pickTasks(scope: RunScope): BenchTask[] {
  if (scope === "full") return TIERS.flatMap((tier) => tasks.filter((t) => t.tier === tier).sort(byIdAsc));
  return TIERS.flatMap((tier) => mainOf(tier).slice(0, 4));
}

export function referenceFor(tier: Tier): Record<ModelAlias, number> {
  const main = tasks.filter((t) => t.twinOf === null && t.tier === tier);
  const mean = (m: ModelAlias) => main.reduce((s, t) => s + t.pHat[m], 0) / main.length;
  return { haiku: mean("haiku"), luna: mean("luna") };
}
