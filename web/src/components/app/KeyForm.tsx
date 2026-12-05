"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Button, Field, Input, Notice } from "@/components/ui";
import { api, errorMessage } from "@/components/app/api";

export function KeyForm() {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setBusy(true);
    setError(null);
    try {
      await api("/api/keys", {
        method: "POST",
        body: JSON.stringify({
          label: String(data.get("label") ?? "").trim(),
          key: String(data.get("key") ?? "").trim(),
        }),
      });
      form.reset();
      router.refresh();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="space-y-5">
      <Field label="Label" hint="A name to recognise the key, for example Personal.">
        <Input name="label" required maxLength={60} autoComplete="off" />
      </Field>
      <Field label="OpenRouter key">
        <Input
          name="key"
          type="password"
          required
          autoComplete="off"
          autoCapitalize="off"
          autoCorrect="off"
          spellCheck={false}
        />
      </Field>
      {error ? <Notice tone="bad">{error}</Notice> : null}
      <Button type="submit" disabled={busy}>
        {busy ? "Checking key..." : "Add key"}
      </Button>
    </form>
  );
}
