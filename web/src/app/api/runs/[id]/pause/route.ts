import { NextResponse, type NextRequest } from "next/server";
import { fail, UUID_RE } from "@/lib/http";
import { getRun } from "@/lib/runs";
import { adminClient } from "@/lib/supabase/admin";
import { getUser } from "@/lib/supabase/server";

export const runtime = "nodejs";

export async function POST(_request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const user = await getUser();
  if (!user) return fail(401, "Sign in first.");

  const { id } = await params;
  if (!UUID_RE.test(id)) return fail(400, "Bad run id.");

  const run = await getRun(id);
  if (!run) return fail(404, "Run not found.");
  if (run.status !== "running") return fail(409, `Run is ${run.status}.`);

  const { error } = await adminClient()
    .from("runs")
    .update({ status: "paused", error: null })
    .eq("id", id)
    .eq("user_id", user.id)
    .eq("status", "running");
  if (error) return fail(500, "Could not pause the run.");

  return new NextResponse(null, { status: 204 });
}
