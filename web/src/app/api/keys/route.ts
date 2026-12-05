import { OPENROUTER_BASE } from "@/lib/eval/openrouter";
import { NextResponse, type NextRequest } from "next/server";
import { decrypt, encrypt } from "@/lib/crypto";
import { fail, readBody } from "@/lib/http";
import { adminClient } from "@/lib/supabase/admin";
import { getUser } from "@/lib/supabase/server";

export const runtime = "nodejs";

export async function POST(request: NextRequest) {
  const user = await getUser();
  if (!user) return fail(401, "Sign in first.");

  const body = await readBody(request);
  const label = typeof body?.label === "string" ? body.label.trim() : "";
  const key = typeof body?.key === "string" ? body.key.trim() : "";
  if (label.length < 1 || label.length > 60) return fail(400, "Label must be 1 to 60 characters.");
  if (key.length < 8 || key.length > 300) return fail(400, "Key must be 8 to 300 characters.");

  const admin = adminClient();
  const { data: same } = await admin
    .from("api_keys")
    .select("label, ciphertext")
    .eq("user_id", user.id)
    .eq("last4", key.slice(-4));
  const dupe = (same ?? []).find((row) => {
    try {
      return decrypt(row.ciphertext as string) === key;
    } catch {
      return false;
    }
  });
  if (dupe) return fail(409, `This key is already saved as ${dupe.label}.`);

  const check = await fetch(`${OPENROUTER_BASE}/key`, {
    headers: { Authorization: `Bearer ${key}` },
    signal: AbortSignal.timeout(15_000),
  }).catch(() => null);
  if (!check) return fail(502, "Could not reach OpenRouter to check the key.");
  if (!check.ok) return fail(400, "OpenRouter rejected this key.");

  let ciphertext: string;
  try {
    ciphertext = encrypt(key);
  } catch {
    return fail(500, "Could not store the key.");
  }

  const { data, error } = await admin
    .from("api_keys")
    .insert({ user_id: user.id, label, last4: key.slice(-4), ciphertext })
    .select("id, label, last4, provider")
    .single();
  if (error || !data) return fail(500, "Could not store the key.");

  return NextResponse.json(
    { id: data.id, label: data.label, last4: data.last4, provider: data.provider },
    { status: 201 },
  );
}
