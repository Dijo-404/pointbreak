"use client";

import Link from "next/link";
import { createContext, useContext, useState, type ReactNode } from "react";
import { Button, Card, Notice } from "@/components/ui";
import { api, errorMessage } from "@/components/app/api";

const Ctx = createContext<{ runId: string; initial: boolean } | null>(null);

export function PublishProvider({
  runId,
  initial,
  enabled,
  children,
}: {
  runId: string;
  initial: boolean;
  enabled: boolean;
  children: ReactNode;
}) {
  return <Ctx value={enabled ? { runId, initial } : null}>{children}</Ctx>;
}

function usePublish(runId: string, initial: boolean) {
  const [isPublic, setPublic] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function toggle() {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api<{ public: boolean }>(`/api/runs/${runId}/publish`, {
        method: "PUT",
        body: JSON.stringify({ public: !isPublic }),
      });
      setPublic(res.public);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  return { isPublic, busy, error, toggle };
}

const link = "text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink";

export function PublishCard() {
  const ctx = useContext(Ctx);
  if (!ctx) return null;
  return <PublishPanel runId={ctx.runId} initial={ctx.initial} />;
}

function PublishPanel({ runId, initial }: { runId: string; initial: boolean }) {
  const { isPublic, busy, error, toggle } = usePublish(runId, initial);
  const [copied, setCopied] = useState(false);
  const path = `/community/${runId}`;

  async function copy() {
    await navigator.clipboard.writeText(`${window.location.origin}${path}`);
    setCopied(true);
    setTimeout(() => setCopied(false), 1600);
  }

  return (
    <Card className="space-y-4 p-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-display text-xl">{isPublic ? "Published" : "Publish this run"}</h2>
          <p className="mt-1 max-w-2xl text-sm text-mute">
            {isPublic
              ? "Anyone can open this run without signing in. It shows the name, model id, scope, accuracy by tier and the parsed answer to every task."
              : "One click puts this run on the community page and the leaderboard. Model replies, keys and your account details stay private."}
          </p>
          {isPublic ? (
            <p className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
              <Link href={path} className={link}>
                Open the public page
              </Link>
              <button type="button" onClick={copy} className={link}>
                {copied ? "Link copied" : "Copy link"}
              </button>
              <Link href="/community" className={link}>
                Community runs
              </Link>
            </p>
          ) : null}
        </div>
        <Button variant={isPublic ? "secondary" : "primary"} onClick={toggle} disabled={busy}>
          {busy ? "Saving..." : isPublic ? "Unpublish" : "Publish"}
        </Button>
      </div>
      {error ? <Notice tone="bad">{error}</Notice> : null}
    </Card>
  );
}

export function PublishToggle({ runId, initial, name }: { runId: string; initial: boolean; name: string }) {
  const { isPublic, busy, error, toggle } = usePublish(runId, initial);
  return (
    <span className="relative z-10 inline-flex flex-wrap items-center gap-x-3 gap-y-1">
      <Button
        variant={isPublic ? "secondary" : "primary"}
        className="h-8 px-3 text-xs"
        onClick={toggle}
        disabled={busy}
        aria-label={`${isPublic ? "Unpublish" : "Publish"} ${name}`}
      >
        {busy ? "Saving..." : isPublic ? "Unpublish" : "Publish"}
      </Button>
      {isPublic ? (
        <Link href={`/community/${runId}`} className={`text-xs ${link}`}>
          Public page
        </Link>
      ) : null}
      {error ? <span role="alert" className="text-xs text-bad">{error}</span> : null}
    </span>
  );
}
