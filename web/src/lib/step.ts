import { createHmac, timingSafeEqual } from "node:crypto";
import { readFile } from "node:fs/promises";
import path from "node:path";
import type { SupabaseClient } from "@supabase/supabase-js";
import { getTask } from "@/lib/bench";
import { decrypt } from "@/lib/crypto";
import { askModel, ProviderError, type ModelReply } from "@/lib/eval/openrouter";
import { SYSTEM_PROMPT } from "@/lib/eval/prompt";
import { parse, score } from "@/lib/eval/parse";
import { getRun, tally } from "@/lib/runs";
import { adminClient } from "@/lib/supabase/admin";
import type { BenchTask, Run, RunStatus } from "@/lib/types";

export const STEP_HEADER = "x-step-token";
export const BATCH = 3;
export const FLOOR_USD = 0.05;
const RETRIES = 3;

type Outcome = { kind: "done" } | { kind: "capped" } | { kind: "failed"; error: string; fatal: boolean };

function sign(runId: string): string {
  const secret = process.env.KEY_ENCRYPTION_SECRET;
  if (!secret) throw new Error("KEY_ENCRYPTION_SECRET is not set.");
  return createHmac("sha256", secret).update(`step:${runId}`).digest("hex");
}

export function validStepToken(runId: string, token: string): boolean {
  const given = Buffer.from(token);
  const want = Buffer.from(sign(runId));
  return given.length === want.length && timingSafeEqual(given, want);
}

// The hold per call: the dearest call seen in this run, never below the floor.
export function estimate(maxObserved: number): number {
  return Math.max(FLOOR_USD, maxObserved);
}

// The first call of a run goes alone so later holds rest on a real cost.
export function batchSize(doneCount: number): number {
  return doneCount === 0 ? 1 : BATCH;
}

export function capReached(spent: number, maxUsd: number, hold: number): boolean {
  return spent + hold > maxUsd;
}

function describe(err: unknown): string {
  return err instanceof ProviderError ? `OpenRouter returned HTTP ${err.status}` : "Model call failed.";
}

function transient(err: unknown): boolean {
  return !(err instanceof ProviderError) || err.status === 429 || err.status >= 500;
}

async function callWithRetry(apiKey: string, run: Run, task: BenchTask) {
  const image = await readFile(path.join(process.cwd(), "public", "benchmark", `${task.id}.png`));
  for (let attempt = 0; ; attempt++) {
    try {
      return await askModel({ apiKey, model: run.model_id, system: SYSTEM_PROMPT, question: task.question, image });
    } catch (err) {
      if (!transient(err) || attempt >= RETRIES) throw err;
      await new Promise((resolve) => setTimeout(resolve, 1000 * 2 ** attempt));
    }
  }
}

async function settle(admin: SupabaseClient, runId: string, held: number, actual: number) {
  const { error } = await admin.rpc("settle_spend", { p_run: runId, p_reserved: held, p_actual: actual });
  if (error) throw new Error(`Could not settle spend: ${error.message}`);
}

async function runTask(admin: SupabaseClient, run: Run, apiKey: string, taskId: string, hold: number): Promise<Outcome> {
  const task = getTask(taskId);
  if (!task) return { kind: "failed", error: "Task is not part of this run.", fatal: false };

  const reserved = await admin.rpc("reserve_spend", { p_run: run.id, p_amount: hold });
  if (reserved.error) throw new Error(`Could not reserve spend: ${reserved.error.message}`);
  if (reserved.data !== true) return { kind: "capped" };

  let reply: ModelReply;
  try {
    reply = await callWithRetry(apiKey, run, task);
  } catch (err) {
    await settle(admin, run.id, hold, 0);
    const fatal =
      err instanceof ProviderError && err.status === 401
        ? "OpenRouter rejected the API key."
        : err instanceof ProviderError && err.status === 402
          ? "OpenRouter reports no credit left."
          : null;
    return { kind: "failed", error: fatal ?? describe(err), fatal: fatal !== null };
  }
  await settle(admin, run.id, hold, reply.costUsd ?? 0);

  const parsed = parse(reply.text);
  const { error } = await admin.from("run_results").insert({
    run_id: run.id,
    task_id: taskId,
    tier: task.tier,
    twin_of: task.twinOf,
    correct: score(parsed, task.answer).exact,
    parse_fail: parsed === null,
    parsed,
    response: reply.text,
    prompt_tokens: reply.promptTokens,
    completion_tokens: reply.completionTokens,
    cost_usd: reply.costUsd,
    latency_ms: reply.latencyMs,
    finish_reason: reply.finishReason,
  });
  return error ? { kind: "failed", error: "Could not save the result.", fatal: false } : { kind: "done" };
}

async function loadKey(admin: SupabaseClient, run: Run): Promise<{ apiKey: string } | { error: string }> {
  const row = run.api_key_id
    ? (await admin.from("api_keys").select("ciphertext").eq("id", run.api_key_id).eq("user_id", run.user_id).maybeSingle()).data
    : null;
  if (!row) return { error: "The API key for this run was deleted." };
  try {
    return { apiKey: decrypt(row.ciphertext as string) };
  } catch {
    return { error: "Could not read the stored key." };
  }
}

async function runBatch(admin: SupabaseClient, run: Run): Promise<RunStatus> {
  const before = await tally(run.id, admin);
  const pending = run.task_ids.filter((id) => !before.ids.has(id)).slice(0, batchSize(before.ids.size));

  let status: RunStatus = "running";
  let error: string | null = null;
  const key = await loadKey(admin, run);
  if ("error" in key) {
    status = "failed";
    error = key.error;
  } else {
    const hold = estimate(before.maxCost);
    const outcomes = await Promise.all(pending.map((id) => runTask(admin, run, key.apiKey, id, hold)));
    const failures = outcomes.flatMap((o) => (o.kind === "failed" ? [o] : []));
    const fatal = failures.find((o) => o.fatal);
    const t = await tally(run.id, admin);
    const fresh = await getRun(run.id, admin);
    // A refused hold means the cap only when settled spend leaves no room; otherwise it was contention.
    const capped =
      outcomes.some((o) => o.kind === "capped") &&
      fresh !== null &&
      capReached(Number(fresh.spent_usd), Number(fresh.max_usd), estimate(t.maxCost));

    if (fatal) {
      status = "failed";
      error = fatal.error;
    } else if (run.task_ids.every((id) => t.ids.has(id))) {
      status = "done";
    } else if (capped) {
      status = "paused";
      error = "budget cap reached";
    } else if (failures.length > 0 && failures.length === outcomes.length) {
      status = "paused";
      error = `${failures.length} task${failures.length > 1 ? "s" : ""} failed: ${failures[0].error}`;
    }

    // Parallel batches race here: the counter never moves backwards.
    await admin.from("runs").update({ n_done: t.ids.size }).eq("id", run.id).lte("n_done", t.ids.size);
  }

  const finished = status === "done" || status === "failed";
  await admin
    .from("runs")
    .update({ status, error, finished_at: finished ? new Date().toISOString() : null })
    .eq("id", run.id)
    .in("status", finished ? ["queued", "running", "paused"] : ["queued", "running"]);
  return status;
}

// Never derived from the request: the call carries the step token.
export function appOrigin(env: Partial<Record<string, string>> = process.env): string {
  if (env.APP_ORIGIN) return env.APP_ORIGIN.replace(/\/+$/, "");
  if (env.VERCEL_URL) return `https://${env.VERCEL_URL}`;
  return `http://localhost:${env.PORT ?? 3000}`;
}

async function kick(runId: string) {
  const bypass = process.env.VERCEL_AUTOMATION_BYPASS_SECRET;
  const res = await fetch(`${appOrigin()}/api/runs/${runId}/step`, {
    method: "POST",
    headers: { [STEP_HEADER]: sign(runId), ...(bypass ? { "x-vercel-protection-bypass": bypass } : {}) },
    signal: AbortSignal.timeout(30_000),
  });
  if (!res.ok && res.status !== 409) throw new Error(`Next batch was refused with HTTP ${res.status}.`);
}

// Runs one batch, then hands the next one to a fresh request so each batch gets its own time limit.
export async function advance(runId: string): Promise<void> {
  const admin = adminClient();
  try {
    const run = await getRun(runId, admin);
    if (!run || run.status !== "running") return;
    if ((await runBatch(admin, run)) === "running") await kick(runId);
  } catch (err) {
    console.error("run step failed", runId, err);
    await admin
      .from("runs")
      .update({ status: "paused", error: "The run stopped unexpectedly. Resume to continue." })
      .eq("id", runId)
      .eq("status", "running");
  }
}
