import { after, NextResponse, type NextRequest } from "next/server";
import { fail, UUID_RE } from "@/lib/http";
import { getRun } from "@/lib/runs";
import { advance, STEP_HEADER, validStepToken } from "@/lib/step";
import { adminClient } from "@/lib/supabase/admin";
import { getUser } from "@/lib/supabase/server";
import type { Run } from "@/lib/types";

export const runtime = "nodejs";
export const maxDuration = 300;

const STARTABLE = ["queued", "running", "paused"];

// Starts or resumes a run and returns at once; batches then chain on the server until the run stops.
export async function POST(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!UUID_RE.test(id)) return fail(400, "Bad run id.");

  const admin = adminClient();
  const token = request.headers.get(STEP_HEADER);
  let run: Run | null;

  if (token) {
    if (!validStepToken(id, token)) return fail(401, "Bad step token.");
    run = await getRun(id, admin);
    if (!run) return fail(404, "Run not found.");
    if (run.status !== "running") return fail(409, `Run is ${run.status}.`);
  } else {
    const user = await getUser();
    if (!user) return fail(401, "Sign in first.");
    run = await getRun(id);
    if (!run) return fail(404, "Run not found.");
    if (!STARTABLE.includes(run.status)) return fail(409, `Run is ${run.status}.`);
    const { data } = await admin
      .from("runs")
      .update({ status: "running", error: null, finished_at: null, reserved_usd: 0 })
      .eq("id", id)
      .eq("user_id", user.id)
      .in("status", STARTABLE)
      .select("*")
      .maybeSingle();
    if (!data) return fail(409, "Run is no longer active.");
    run = data as Run;
  }

  after(() => advance(id));
  return NextResponse.json({ run }, { status: 202 });
}
