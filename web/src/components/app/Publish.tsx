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

export function PublishCard() {
  const ctx = useContext(Ctx);
  const [isPublic, setPublic] = useState(ctx?.initial ?? false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  if (!ctx) return null;

  async function toggle() {
    if (!ctx || busy) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api<{ public: boolean }>(`/api/runs/${ctx.runId}/publish`, {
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

  return (
    <Card className="space-y-4 p-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-display text-xl">Public leaderboard</h2>
          <p className="mt-1 max-w-2xl text-sm text-mute">
            {isPublic
              ? "This run is public. Anyone can see its name, model id, scope, per-tier accuracy and finish date."
              : "Publish to show this run’s name, model id, scope, per-tier accuracy and finish date to anyone. Responses, keys and your account details stay private."}{" "}
            {isPublic ? (
              <Link href="/leaderboard" className="text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink">
                View the leaderboard
              </Link>
            ) : null}
          </p>
        </div>
        <Button variant={isPublic ? "secondary" : "primary"} onClick={toggle} disabled={busy}>
          {busy ? "Saving..." : isPublic ? "Make private" : "Make public"}
        </Button>
      </div>
      {error ? <Notice tone="bad">{error}</Notice> : null}
    </Card>
  );
}
