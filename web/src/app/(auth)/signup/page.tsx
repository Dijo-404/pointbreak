import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { safeNext } from "@/lib/safe-next";
import { AuthForm } from "@/components/app/AuthForm";
import { AuthFrame } from "@/components/app/AuthFrame";
import { getUser } from "@/lib/supabase/server";
import { signUp } from "../actions";

export const metadata: Metadata = { title: "Sign up | Pointbreak" };

export default async function SignupPage({ searchParams }: { searchParams: Promise<{ next?: string }> }) {
  const { next } = await searchParams;
  const target = safeNext(next);

  if (await getUser()) redirect(target);

  const query = next ? `?next=${encodeURIComponent(next)}` : "";
  return (
    <AuthFrame
      title="Create account"
      footer={
        <>
          Already have an account?{" "}
          <Link href={`/login${query}`} className="-my-2.5 inline-block py-2.5 font-medium text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink">
            Sign in
          </Link>
        </>
      }
    >
      <AuthForm mode="signup" next={target} action={signUp} />
    </AuthFrame>
  );
}
