import { NextResponse, type NextRequest } from "next/server";
import { fail, UUID_RE } from "@/lib/http";
import { createClient, getUser } from "@/lib/supabase/server";

export const runtime = "nodejs";

export async function DELETE(_request: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  const user = await getUser();
  if (!user) return fail(401, "Sign in first.");

  const { id } = await params;
  if (!UUID_RE.test(id)) return fail(400, "Bad key id.");

  const supabase = await createClient();
  const { data, error } = await supabase.from("api_keys").delete().eq("id", id).select("id");
  if (error) return fail(500, "Could not delete the key.");
  if (!data?.length) return fail(404, "Key not found.");

  return new NextResponse(null, { status: 204 });
}
