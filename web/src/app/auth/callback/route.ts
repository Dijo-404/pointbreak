import { NextResponse, type NextRequest } from "next/server";
import { safeNext } from "@/lib/safe-next";
import { createClient } from "@/lib/supabase/server";

export const runtime = "nodejs";

export async function GET(request: NextRequest) {
  const code = request.nextUrl.searchParams.get("code");
  const next = request.nextUrl.searchParams.get("next") ?? "/app";
  const target = safeNext(next);

  if (!code) return NextResponse.redirect(new URL("/login?error=missing_code", request.url));

  const supabase = await createClient();
  const { error } = await supabase.auth.exchangeCodeForSession(code);
  if (error) return NextResponse.redirect(new URL("/login?error=auth", request.url));

  const dest = new URL(target, request.url);
  return NextResponse.redirect(dest.origin === request.nextUrl.origin ? dest : new URL("/app", request.url));
}
