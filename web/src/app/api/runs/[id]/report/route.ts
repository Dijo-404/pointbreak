import { NextResponse, type NextRequest } from "next/server";
import { fail, UUID_RE } from "@/lib/http";
import { buildReport } from "@/lib/report";
import { getReviewRows, getRun } from "@/lib/runs";
import { summarizeRun } from "@/lib/summary";
import { adminClient } from "@/lib/supabase/admin";
import { createClient, getUser } from "@/lib/supabase/server";

export const runtime = "nodejs";

type Params = { params: Promise<{ id: string }> };

export async function POST(_request: NextRequest, { params }: Params) {
  const user = await getUser();
  if (!user) return fail(401, "Sign in first.");

  const { id } = await params;
  if (!UUID_RE.test(id)) return fail(400, "Bad run id.");

  const run = await getRun(id);
  if (!run) return fail(404, "Run not found.");

  const rows = await getReviewRows(id);
  const report = buildReport(run, rows, summarizeRun(run, rows));

  const supabase = await createClient();
  const { data: existing, error: findError } = await supabase
    .from("reports")
    .select("id")
    .eq("user_id", user.id)
    .eq("run_id", id)
    .limit(1)
    .maybeSingle();
  if (findError) return fail(500, "Could not save the report.");

  if (existing) {
    // reports has no update policy, so the update runs as admin scoped to this user's row
    const { error: updateError } = await adminClient()
      .from("reports")
      .update({ title: report.title, markdown: report.markdown })
      .eq("id", existing.id)
      .eq("user_id", user.id);
    if (updateError) return fail(500, "Could not save the report.");
    return NextResponse.json({ id: existing.id, title: report.title });
  }

  const { data, error } = await supabase
    .from("reports")
    .insert({ user_id: user.id, run_id: id, title: report.title, markdown: report.markdown })
    .select("id")
    .single();
  if (error || !data) return fail(500, "Could not save the report.");

  return NextResponse.json({ id: data.id, title: report.title }, { status: 201 });
}

export async function GET(request: NextRequest, { params }: Params) {
  const user = await getUser();
  if (!user) return fail(401, "Sign in first.");

  const { id } = await params;
  if (!UUID_RE.test(id)) return fail(400, "Bad run id.");

  const format = request.nextUrl.searchParams.get("format") ?? "md";
  if (format !== "md" && format !== "html") return fail(400, "Format must be md or html.");

  const run = await getRun(id);
  if (!run) return fail(404, "Run not found.");

  const rows = await getReviewRows(id);
  const report = buildReport(run, rows, summarizeRun(run, rows));
  const isHtml = format === "html";
  return new NextResponse(isHtml ? report.html : report.markdown, {
    headers: {
      "Content-Type": isHtml ? "text/html; charset=utf-8" : "text/markdown; charset=utf-8",
      "Content-Disposition": `attachment; filename="pointbreak-${id}.${format}"`,
    },
  });
}
