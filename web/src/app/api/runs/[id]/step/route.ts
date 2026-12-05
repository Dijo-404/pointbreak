import { readFile } from "node:fs/promises";
import path from "node:path";
import { NextResponse, type NextRequest } from "next/server";
import { getTask } from "@/lib/bench";
import { decrypt } from "@/lib/crypto";
import { fail, readBody, UUID_RE } from "@/lib/http";
import { askModel, ProviderError } from "@/lib/eval/openrouter";
import { SYSTEM_PROMPT } from "@/lib/eval/prompt";
import { parse, score } from "@/lib/eval/parse";
import { getRun, tally } from "@/lib/runs";
import { adminClient } from "@/lib/supabase/admin";
import { getUser } from "@/lib/supabase/server";
import type { BenchTask, Run, StepResponse } from "@/lib/types";

export const runtime = "nodejs";
export const maxDuration = 300;

const RETRIES = 3;
const INACTIVE = ["done", "cancelled", "failed", "paused"];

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

export async function POST(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const user = await getUser();
  if (!user) return fail(401, "Sign in first.");

  const { id } = await params;
  if (!UUID_RE.test(id)) return fail(400, "Bad run id.");

  const body = await readBody(request);
  const taskIds = Array.isArray(body?.taskIds) && body.taskIds.every((t) => typeof t === "string") ? (body.taskIds as string[]) : null;
  if (!taskIds || taskIds.length < 1 || taskIds.length > 3) return fail(400, "taskIds must list 1 to 3 task ids.");

  const run = await getRun(id);
  if (!run) return fail(404, "Run not found.");
  if (INACTIVE.includes(run.status)) return fail(409, `Run is ${run.status}.`);

  const admin = adminClient();
  const keyRow = run.api_key_id
    ? (await admin.from("api_keys").select("ciphertext").eq("id", run.api_key_id).eq("user_id", user.id).maybeSingle()).data
    : null;
  if (!keyRow) return fail(409, "The API key for this run was deleted.");
  let apiKey: string;
  try {
    apiKey = decrypt(keyRow.ciphertext as string);
  } catch {
    return fail(500, "Could not read the stored key.");
  }

  const done: StepResponse["done"] = [];
  const failed: StepResponse["failed"] = [];
  let fatal: string | null = null;

  for (const taskId of taskIds) {
    const before = await tally(id);
    if (before.ids.has(taskId)) continue;
    const task = run.task_ids.includes(taskId) ? getTask(taskId) : undefined;
    if (!task) {
      failed.push({ taskId, error: "Task is not part of this run." });
      continue;
    }
    if (before.spent >= Number(run.max_usd)) break;

    let reply: Awaited<ReturnType<typeof askModel>>;
    try {
      reply = await callWithRetry(apiKey, run, task);
    } catch (err) {
      if (err instanceof ProviderError && err.status === 401) fatal = "OpenRouter rejected the API key.";
      else if (err instanceof ProviderError && err.status === 402) fatal = "OpenRouter reports no credit left.";
      if (fatal) break;
      failed.push({ taskId, error: describe(err) });
      continue;
    }

    const parsed = parse(reply.text);
    const correct = score(parsed, task.answer).exact;
    const { error } = await admin.from("run_results").insert({
      run_id: id,
      task_id: taskId,
      tier: task.tier,
      twin_of: task.twinOf,
      correct,
      parse_fail: parsed === null,
      parsed,
      response: reply.text,
      prompt_tokens: reply.promptTokens,
      completion_tokens: reply.completionTokens,
      cost_usd: reply.costUsd,
      latency_ms: reply.latencyMs,
    });
    if (error) {
      failed.push({ taskId, error: "Could not save the result." });
      continue;
    }
    done.push({ taskId, correct, parseFail: parsed === null, costUsd: reply.costUsd });
  }

  const t = await tally(id);
  const complete = run.task_ids.every((task) => t.ids.has(task));
  const overBudget = t.spent >= Number(run.max_usd);
  const status = fatal ? "failed" : complete ? "done" : overBudget ? "paused" : "running";
  const error = fatal ?? (status === "paused" ? "budget cap reached" : null);
  const finished = status === "done" || status === "failed";
  // Parallel steps race here: counters never move backwards and a stale step cannot revive or reopen a run.
  await admin.from("runs").update({ spent_usd: t.spent, n_done: t.ids.size }).eq("id", id).lte("n_done", t.ids.size);
  await admin
    .from("runs")
    .update({ status, error, finished_at: finished ? new Date().toISOString() : null })
    .eq("id", id)
    .in("status", finished ? ["queued", "running", "paused"] : ["queued", "running"]);

  const fresh = await getRun(id);
  const response: StepResponse = { done, failed, run: fresh ?? run };
  return NextResponse.json(response);
}
