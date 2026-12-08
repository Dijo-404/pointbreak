import { NextResponse, type NextRequest } from "next/server";
import { fail, readBody, UUID_RE } from "@/lib/http";
import { getRun } from "@/lib/runs";
import { adminClient } from "@/lib/supabase/admin";
import { getUser } from "@/lib/supabase/server";

export const runtime = "nodejs";

export async function PUT(request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const user = await getUser();
  if (!user) return fail(401, "Sign in first.");

  const { id } = await params;
  if (!UUID_RE.test(id)) return fail(400, "Bad run id.");

  const body = await readBody(request);
  if (typeof body?.public !== "boolean") return fail(400, "Send public as true or false.");

  const run = await getRun(id);
  if (!run) return fail(404, "Run not found.");
  if (body.public && run.status !== "done") return fail(409, "Only finished runs can be made public.");

  // browsers cannot write runs columns, so the flag is set as admin on the owner's row
  const { data, error } = await adminClient()
    .from("runs")
    .update({ public: body.public })
    .eq("id", id)
    .eq("user_id", user.id)
    .select("id")
    .maybeSingle();
  if (error || !data) return fail(500, "Could not update the run.");

  return NextResponse.json({ public: body.public });
}
