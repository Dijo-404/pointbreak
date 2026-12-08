import { NextResponse, type NextRequest } from "next/server";
import { fail, UUID_RE } from "@/lib/http";
import { getRun, tally } from "@/lib/runs";
import { adminClient } from "@/lib/supabase/admin";
import { getUser } from "@/lib/supabase/server";
import type { Run } from "@/lib/types";

export const runtime = "nodejs";

const OPEN = ["queued", "running", "paused"];

export async function GET(_request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const user = await getUser();
  if (!user) return fail(401, "Sign in first.");

  const { id } = await params;
  if (!UUID_RE.test(id)) return fail(400, "Bad run id.");

  let run = await getRun(id);
  if (!run) return fail(404, "Run not found.");

  const t = await tally(id);
  const remaining = run.task_ids.filter((task) => !t.ids.has(task));
  if (remaining.length === 0 && OPEN.includes(run.status)) {
    const { data } = await adminClient()
      .from("runs")
      .update({ status: "done", n_done: t.ids.size, error: null, finished_at: new Date().toISOString() })
      .eq("id", id)
      .eq("user_id", user.id)
      .in("status", OPEN)
      .select("*")
      .maybeSingle();
    if (data) run = data as Run;
  }
  return NextResponse.json({ run, remaining });
}
