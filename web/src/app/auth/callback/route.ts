import { NextResponse, type NextRequest } from "next/server";
import { createClient } from "@/lib/supabase/server";

export const runtime = "nodejs";

export async function GET(request: NextRequest) {
  const code = request.nextUrl.searchParams.get("code");
  const next = request.nextUrl.searchParams.get("next") ?? "/app";
  const target = next.startsWith("/") && !next.startsWith("//") ? next : "/app";

  if (!code) return NextResponse.redirect(new URL("/login?error=missing_code", request.url));

  const supabase = await createClient();
  const { error } = await supabase.auth.exchangeCodeForSession(code);
  if (error) return NextResponse.redirect(new URL("/login?error=auth", request.url));

  return NextResponse.redirect(new URL(target, request.url));
}
