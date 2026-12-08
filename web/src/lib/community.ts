import "server-only";
import { getReviewRows } from "@/lib/runs";
import { adminClient } from "@/lib/supabase/admin";
import { UUID_RE } from "@/lib/http";
import { summarizeRun } from "@/lib/summary";
import type { ReviewRow, RunScope, RunSummary } from "@/lib/types";

export interface PublicRun {
  name: string;
  model_id: string;
  scope: RunScope;
  finished_at: string | null;
}

// Public runs are read with the service role, so every query must keep the public and done filters.
// Publishing shares accuracy and parsed answers only: replies, errors, cost, tokens and latency stay private.
export async function getPublicRun(id: string): Promise<{ run: PublicRun; rows: ReviewRow[]; summary: RunSummary } | null> {
  if (!UUID_RE.test(id)) return null;
  const admin = adminClient();
  const { data, error } = await admin.from("runs").select("*").eq("id", id).eq("public", true).eq("status", "done").maybeSingle();
  if (error) throw new Error(`Could not load the run: ${error.message}`);
  if (!data) return null;
  const rows = (await getReviewRows(id, admin)).map(
    (row): ReviewRow => ({
      ...row,
      response: null,
      error: null,
      cost_usd: null,
      prompt_tokens: null,
      completion_tokens: null,
      latency_ms: null,
      finish_reason: null,
    }),
  );
  const summary = { ...summarizeRun(data, rows), costUsd: 0 };
  const { name, model_id, scope, finished_at } = data;
  return { run: { name, model_id, scope, finished_at }, rows, summary };
}
