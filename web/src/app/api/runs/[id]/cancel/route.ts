import { NextResponse, type NextRequest } from "next/server";
import { fail, UUID_RE } from "@/lib/http";
import { getRun } from "@/lib/runs";
import { createClient, getUser } from "@/lib/supabase/server";

export const runtime = "nodejs";

const ACTIVE = ["queued", "running", "paused"];

export async function POST(_request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const user = await getUser();
  if (!user) return fail(401, "Sign in first.");

  const { id } = await params;
  if (!UUID_RE.test(id)) return fail(400, "Bad run id.");

  const run = await getRun(id);
  if (!run) return fail(404, "Run not found.");
  if (!ACTIVE.includes(run.status)) return fail(409, `Run is ${run.status}.`);

  const supabase = await createClient();
  const { error } = await supabase
    .from("runs")
    .update({ status: "cancelled", finished_at: new Date().toISOString() })
    .eq("id", id);
  if (error) return fail(500, "Could not cancel the run.");

  return new NextResponse(null, { status: 204 });
}
