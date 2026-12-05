// Video-only stand-in: serves one run rebuilt from recorded Luna answers. No network, no database.
import type { User } from "@supabase/supabase-js";
import rows from "@/data/demo-rows.json";

const ID = "11111111-1111-4111-8111-111111111111";
const at = "2026-12-05T12:00:00.000Z";
const spent = rows.reduce((s, r) => s + (r.cost_usd ?? 0), 0);

const run = {
  id: ID, user_id: "demo", name: "Luna replay: 20 Frontier tasks + 10 twins", model_id: "openai/gpt-6-luna",
  provider: "openrouter", api_key_id: null, scope: "full", status: "done", max_usd: 2, spent_usd: spent,
  n_total: rows.length, n_done: rows.length, task_ids: rows.map((r) => r.task_id),
  settings: { temperature: 0, max_tokens: 6000, image_long_side: 1024, prompt_version: "v1" },
  error: null, created_at: at, finished_at: at,
};

const tables: Record<string, object[]> = {
  runs: [run],
  run_results: rows.map((r) => ({ ...r, run_id: ID, created_at: at })),
  api_keys: [],
  reports: [],
};

function query(data: object[]) {
  const q = {
    select: () => q,
    order: () => q,
    limit: () => q,
    eq: (col: string, val: unknown) => query(data.filter((d) => (d as Record<string, unknown>)[col] === val)),
    maybeSingle: async () => ({ data: data[0] ?? null, error: null }),
    single: async () => ({ data: data[0] ?? null, error: null }),
    then: (ok: (v: { data: object[]; error: null }) => unknown) => ok({ data, error: null }),
  };
  return q;
}

export function isConfigured(): boolean {
  return true;
}

export async function createClient() {
  return { from: (table: string) => query(tables[table] ?? []), auth: { getUser: async () => ({ data: { user } }) } } as never;
}

const user = { id: "demo", email: "demo@local" } as User;

export async function getUser(): Promise<User | null> {
  return user;
}
