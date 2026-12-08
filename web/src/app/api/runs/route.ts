import { NextResponse, type NextRequest } from "next/server";
import { pickTasks } from "@/lib/bench";
import { loadVisionModels } from "@/lib/eval/models";
import { fail, readBody, UUID_RE } from "@/lib/http";
import { RUN_SETTINGS } from "@/lib/runs";
import { createClient, getUser } from "@/lib/supabase/server";

export const runtime = "nodejs";

const MODEL_RE = /^[\w.-]+\/[\w.:-]+$/;

export async function POST(request: NextRequest) {
  const user = await getUser();
  if (!user) return fail(401, "Sign in first.");

  const body = await readBody(request);
  const name = typeof body?.name === "string" ? body.name.trim() : "";
  const modelId = typeof body?.modelId === "string" ? body.modelId.trim() : "";
  const apiKeyId = typeof body?.apiKeyId === "string" ? body.apiKeyId : "";
  const scope = body?.scope;
  const maxUsd = body?.maxUsd;

  if (name.length < 1 || name.length > 80) return fail(400, "Name must be 1 to 80 characters.");
  if (!MODEL_RE.test(modelId)) return fail(400, "Model id must look like provider/model.");
  const models = await loadVisionModels();
  if (models && !models.some((m) => m.id === modelId)) {
    return fail(400, `${modelId} is not an OpenRouter model that accepts images. Pick one from the list.`);
  }
  if (!UUID_RE.test(apiKeyId)) return fail(400, "Pick an OpenRouter key.");
  if (scope !== "quick" && scope !== "full") return fail(400, "Scope must be quick or full.");
  if (typeof maxUsd !== "number" || !Number.isFinite(maxUsd) || maxUsd < 0.1 || maxUsd > 25) {
    return fail(400, "Spend cap must be between 0.10 and 25 USD.");
  }

  const supabase = await createClient();
  const { data: key } = await supabase.from("api_keys").select("id").eq("id", apiKeyId).maybeSingle();
  if (!key) return fail(400, "OpenRouter key not found.");

  const tasks = pickTasks(scope);
  const { data, error } = await supabase
    .from("runs")
    .insert({
      user_id: user.id,
      name,
      model_id: modelId,
      provider: "openrouter",
      api_key_id: apiKeyId,
      scope,
      status: "queued",
      max_usd: maxUsd,
      n_total: tasks.length,
      task_ids: tasks.map((t) => t.id),
      settings: RUN_SETTINGS,
    })
    .select("id")
    .single();
  if (error || !data) return fail(500, "Could not create the run.");

  return NextResponse.json({ id: data.id }, { status: 201 });
}
