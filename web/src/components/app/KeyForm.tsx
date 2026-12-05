"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Button, Field, Input, Notice } from "@/components/ui";
import { api, errorMessage } from "@/components/app/api";

export function KeyForm() {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [invalid, setInvalid] = useState<"label" | "key" | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    const label = String(data.get("label") ?? "").trim();
    const key = String(data.get("key") ?? "").trim();
    const missing = !label ? "label" : !key ? "key" : null;
    setInvalid(missing);
    if (missing) {
      setError(missing === "label" ? "Enter a label." : "Enter your OpenRouter key.");
      form.querySelector<HTMLInputElement>(`[name=${missing}]`)?.focus();
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api("/api/keys", { method: "POST", body: JSON.stringify({ label, key }) });
      form.reset();
      router.refresh();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form noValidate onSubmit={onSubmit} className="space-y-5">
      <Field label="Label" hint="A name to recognise the key, for example Personal.">
        <Input
          name="label"
          required
          maxLength={60}
          autoComplete="off"
          aria-invalid={invalid === "label" || undefined}
          aria-describedby={invalid === "label" ? "key-error" : undefined}
        />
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
          aria-invalid={invalid === "key" || undefined}
          aria-describedby={invalid === "key" ? "key-error" : undefined}
        />
      </Field>
      {error ? (
        <div id="key-error">
          <Notice tone="bad">{error}</Notice>
        </div>
      ) : null}
      <Button type="submit" aria-disabled={busy || undefined} className="aria-disabled:opacity-50">
        {busy ? "Checking key..." : "Add key"}
      </Button>
    </form>
  );
}
