import Link from "next/link";
import { redirect } from "next/navigation";
import { AuthForm } from "@/components/app/AuthForm";
import { AuthFrame } from "@/components/app/AuthFrame";
import { getUser } from "@/lib/supabase/server";
import { signUp } from "../actions";

export default async function SignupPage({ searchParams }: { searchParams: Promise<{ next?: string }> }) {
  const { next } = await searchParams;
  const target = next && next.startsWith("/") && !next.startsWith("//") ? next : "/app";

  if (await getUser()) redirect(target);

  const query = next ? `?next=${encodeURIComponent(next)}` : "";
  return (
    <AuthFrame
      title="Create account"
      footer={
        <>
          Already have an account?{" "}
          <Link href={`/login${query}`} className="font-medium text-accent underline underline-offset-2">
            Sign in
          </Link>
        </>
      }
    >
      <AuthForm mode="signup" next={target} action={signUp} />
    </AuthFrame>
  );
}
