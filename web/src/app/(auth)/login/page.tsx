import Link from "next/link";
import { redirect } from "next/navigation";
import { safeNext } from "@/lib/safe-next";
import { AuthForm } from "@/components/app/AuthForm";
import { AuthFrame } from "@/components/app/AuthFrame";
import { getUser } from "@/lib/supabase/server";
import { signIn } from "../actions";

export default async function LoginPage({ searchParams }: { searchParams: Promise<{ next?: string }> }) {
  const { next } = await searchParams;
  const target = safeNext(next);

  if (await getUser()) redirect(target);

  const query = next ? `?next=${encodeURIComponent(next)}` : "";
  return (
    <AuthFrame
      title="Sign in"
      footer={
        <>
          No account yet?{" "}
          <Link href={`/signup${query}`} className="font-medium text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink">
            Sign up
          </Link>
        </>
      }
    >
      <AuthForm mode="login" next={target} action={signIn} />
    </AuthFrame>
  );
}
