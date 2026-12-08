import { randomBytes } from "node:crypto";
import { NextResponse, type NextRequest } from "next/server";
import { fail, UUID_RE } from "@/lib/http";
import { adminClient } from "@/lib/supabase/admin";
import { createClient, getUser } from "@/lib/supabase/server";

export const runtime = "nodejs";

type Params = { params: Promise<{ id: string }> };

async function owned(id: string) {
  const user = await getUser();
  if (!user) return fail(401, "Sign in first.");
  if (!UUID_RE.test(id)) return fail(400, "Bad report id.");
  const supabase = await createClient();
  const { data } = await supabase.from("reports").select("id, share_token").eq("id", id).eq("user_id", user.id).maybeSingle();
  if (!data) return fail(404, "Report not found.");
  return { user, report: data as { id: string; share_token: string | null } };
}

// reports has no update policy, so the token is written as admin scoped to the owner's row
async function setToken(id: string, userId: string, token: string | null) {
  const { error } = await adminClient().from("reports").update({ share_token: token }).eq("id", id).eq("user_id", userId);
  return error ? fail(500, "Could not update the share link.") : null;
}

export async function POST(_request: NextRequest, { params }: Params) {
  const found = await owned((await params).id);
  if (found instanceof NextResponse) return found;
  const { user, report } = found;
  if (report.share_token) return NextResponse.json({ token: report.share_token });

  const token = randomBytes(24).toString("base64url");
  return (await setToken(report.id, user.id, token)) ?? NextResponse.json({ token }, { status: 201 });
}

export async function DELETE(_request: NextRequest, { params }: Params) {
  const found = await owned((await params).id);
  if (found instanceof NextResponse) return found;
  return (await setToken(found.report.id, found.user.id, null)) ?? NextResponse.json({ token: null });
}
