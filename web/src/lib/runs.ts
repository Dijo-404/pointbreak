import { getTask } from "@/lib/bench";
import { createClient } from "@/lib/supabase/server";
import type { ApiKeyRow, ReviewRow, Run, RunResult } from "@/lib/types";

export const RUN_SETTINGS = { temperature: 0, max_tokens: 6000, image_long_side: 1024, prompt_version: "v1" } as const;

export async function getRun(id: string): Promise<Run | null> {
  const supabase = await createClient();
  const { data, error } = await supabase.from("runs").select("*").eq("id", id).maybeSingle();
  if (error) throw new Error(`Could not load run: ${error.message}`);
  return (data as Run | null) ?? null;
}

export async function listRuns(): Promise<Run[]> {
  const supabase = await createClient();
  const { data, error } = await supabase.from("runs").select("*").order("created_at", { ascending: false });
  if (error) throw new Error(`Could not list runs: ${error.message}`);
  return (data ?? []) as Run[];
}

export async function listKeys(): Promise<ApiKeyRow[]> {
  const supabase = await createClient();
  const { data, error } = await supabase
    .from("api_keys")
    .select("id, label, provider, last4, created_at")
    .order("created_at", { ascending: false });
  if (error) throw new Error(`Could not list keys: ${error.message}`);
  return (data ?? []) as ApiKeyRow[];
}

export async function storedTaskIds(runId: string): Promise<Set<string>> {
  const supabase = await createClient();
  const { data, error } = await supabase.from("run_results").select("task_id").eq("run_id", runId);
  if (error) throw new Error(`Could not load results: ${error.message}`);
  return new Set((data ?? []).map((r) => r.task_id as string));
}

// Rows exist only for finished tasks, so answers are joined only for finished work.
export async function getReviewRows(runId: string): Promise<ReviewRow[]> {
  const supabase = await createClient();
  const { data, error } = await supabase
    .from("run_results")
    .select("*")
    .eq("run_id", runId)
    .order("created_at", { ascending: true });
  if (error) throw new Error(`Could not load results: ${error.message}`);
  return ((data ?? []) as RunResult[]).flatMap((r): ReviewRow[] => {
    const task = getTask(r.task_id);
    if (!task) return [];
    return [
      {
        ...r,
        answer: task.answer,
        image: task.image,
        question: task.question,
        params: task.params,
        pHat: task.pHat,
        flip: task.flip,
        nFixtures: task.nFixtures,
      },
    ];
  });
}
