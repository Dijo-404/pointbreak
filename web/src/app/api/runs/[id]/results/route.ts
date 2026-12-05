import { NextResponse, type NextRequest } from "next/server";
import { fail, UUID_RE } from "@/lib/http";
import { getReviewRows, getRun } from "@/lib/runs";
import { summarizeRun } from "@/lib/summary";
import { getUser } from "@/lib/supabase/server";

export const runtime = "nodejs";

export async function GET(_request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const user = await getUser();
  if (!user) return fail(401, "Sign in first.");

  const { id } = await params;
  if (!UUID_RE.test(id)) return fail(400, "Bad run id.");

  const run = await getRun(id);
  if (!run) return fail(404, "Run not found.");

  const rows = await getReviewRows(id);
  return NextResponse.json({ run, rows, summary: summarizeRun(run, rows) });
}
