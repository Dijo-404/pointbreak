"use client";

import { useActionState, useEffect, useRef } from "react";
import { Button, Field, Input, Notice } from "@/components/ui";
import type { AuthState } from "@/app/(auth)/actions";

type Props = {
  mode: "login" | "signup";
  next: string;
  action: (state: AuthState, formData: FormData) => Promise<AuthState>;
};

export function AuthForm({ mode, next, action }: Props) {
  const [state, formAction, pending] = useActionState(action, null);
  const signup = mode === "signup";
  const formRef = useRef<HTMLFormElement>(null);

  useEffect(() => {
    if (state?.error) formRef.current?.querySelector<HTMLInputElement>("input[name=password]")?.focus();
  }, [state]);

  if (state?.checkEmail) {
    return (
      <Notice tone="good">
        <p role="status">
          We sent a confirmation link to <strong>{state.email}</strong>. Open it to finish creating your account,
          then sign in.
        </p>
      </Notice>
    );
  }

  return (
    <form ref={formRef} action={formAction} className="space-y-5">
      <input type="hidden" name="next" value={next} />
      <Field label="Email">
        <Input name="email" type="email" autoComplete="email" defaultValue={state?.email} required />
      </Field>
      <Field label="Password" hint={signup ? "At least 8 characters." : undefined}>
        <Input
          name="password"
          type="password"
          autoComplete={signup ? "new-password" : "current-password"}
          minLength={signup ? 8 : undefined}
          required
        />
      </Field>
      {state?.error ? (
        <Notice tone="bad">{state.error}</Notice>
      ) : null}
      <Button type="submit" className="w-full" disabled={pending}>
        {pending ? "Working..." : signup ? "Create account" : "Sign in"}
      </Button>
    </form>
  );
}
