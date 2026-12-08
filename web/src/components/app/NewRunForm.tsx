"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Button, Field, Input, Notice, Select, cx } from "@/components/ui";
import { api, errorMessage } from "@/components/app/api";
import type { VisionModel } from "@/lib/eval/models";
import type { ApiKeyRow, RunScope } from "@/lib/types";

const scopes: Array<{ value: RunScope; title: string; detail: string }> = [
  {
    value: "quick",
    title: "Quick",
    detail: "12 tasks. Roughly 2 to 5 minutes, usually under about 0.5 USD.",
  },
  {
    value: "full",
    title: "Full",
    detail:
      "80 tasks, including 20 Frontier twins. Roughly 15 to 40 minutes, usually 1 to 5 USD for reasoning models.",
  },
];

export function NewRunForm({ keys, models }: { keys: ApiKeyRow[]; models: VisionModel[] }) {
  const router = useRouter();
  const [scope, setScope] = useState<RunScope>("quick");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [invalid, setInvalid] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    const name = String(data.get("name") ?? "").trim();
    const modelId = String(data.get("modelId") ?? "").trim();
    const maxUsd = Number(data.get("maxUsd"));
    const problem: [string, string] | null = !name
      ? ["name", "Enter a run name."]
      : !modelId
        ? ["modelId", "Enter an OpenRouter model id."]
        : !(maxUsd >= 0.1 && maxUsd <= 25)
          ? ["maxUsd", "Spend cap must be between 0.10 and 25 USD."]
          : null;
    setInvalid(problem?.[0] ?? null);
    if (problem) {
      setError(problem[1]);
      form.querySelector<HTMLInputElement>(`[name=${problem[0]}]`)?.focus();
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const { id } = await api<{ id: string }>("/api/runs", {
        method: "POST",
        body: JSON.stringify({ name, modelId, apiKeyId: String(data.get("apiKeyId") ?? ""), scope, maxUsd }),
      });
      router.push(`/app/runs/${id}`);
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }

  if (keys.length === 0) {
    return (
      <Notice tone="warn">
        You need a key before you can start a run.{" "}
        <Link href="/app/keys" className="font-medium underline underline-offset-2">
          Add an OpenRouter key
        </Link>
        .
      </Notice>
    );
  }

  return (
    <form noValidate onSubmit={onSubmit} className="space-y-6">
      <Field label="OpenRouter key" hint="Only the last four characters are shown.">
        <Select name="apiKeyId" required defaultValue={keys[0].id}>
          {keys.map((key) => (
            <option key={key.id} value={key.id}>
              {key.label} (ends in {key.last4})
            </option>
          ))}
        </Select>
      </Field>

      <Field label="Run name">
        <Input name="name" required maxLength={80} defaultValue="My first run" {...invalidProps(invalid === "name")} />
      </Field>

      <Field
        label="OpenRouter model id"
        hint="Pick a model that accepts images, or type the id from OpenRouter. Prices are USD per 1M input tokens."
      >
        <Input
          name="modelId"
          list="vision-models"
          required
          autoComplete="off"
          spellCheck={false}
          placeholder="openai/gpt-4o-mini"
          className="font-mono"
          {...invalidProps(invalid === "modelId")}
        />
        <datalist id="vision-models">
          {models.map((m) => (
            <option key={m.id} value={m.id}>
              {m.pricing === null ? m.name : `${m.name} ($${+m.pricing.toPrecision(3)}/1M)`}
            </option>
          ))}
        </datalist>
      </Field>

      <fieldset className="space-y-3">
        <legend className="mb-1 text-sm font-medium">Scope</legend>
        <div className="grid gap-3 sm:grid-cols-2">
          {scopes.map((option) => {
            const selected = scope === option.value;
            return (
              <label
                key={option.value}
                className={cx(
                  "block cursor-pointer rounded-xl border p-4 transition-colors duration-200 ease-out has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-accent",
                  selected ? "border-ink/60 bg-surface-2" : "border-line bg-card hover:border-line-strong",
                )}
              >
                <span className="flex items-center gap-2">
                  <input
                    type="radio"
                    name="scope"
                    value={option.value}
                    checked={selected}
                    onChange={() => setScope(option.value)}
                    className="accent-white"
                  />
                  <span className={"font-medium"}>{option.title}</span>
                </span>
                <span className="mt-2 block text-sm text-mute">{option.detail}</span>
              </label>
            );
          })}
        </div>
        <p className="text-xs text-mute">
          These are estimates. Time and cost depend on the model you choose.
        </p>
      </fieldset>

      <Field label="Spend cap (USD)" hint="The run stops when spending reaches this amount. Between 0.10 and 25.">
        <Input
          name="maxUsd"
          type="number"
          min={0.1}
          max={25}
          step={0.1}
          defaultValue={2}
          required
          className="tabnum"
          {...invalidProps(invalid === "maxUsd")}
        />
      </Field>

      {error ? (
        <div id="run-error">
          <Notice tone="bad">{error}</Notice>
        </div>
      ) : null}

      <Button type="submit" aria-disabled={busy || undefined} className="aria-disabled:opacity-50">
        {busy ? "Starting..." : "Create run"}
      </Button>
    </form>
  );
}

function invalidProps(on: boolean) {
  return on ? { "aria-invalid": true, "aria-describedby": "run-error" } : {};
}
