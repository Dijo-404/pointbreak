"use client";

import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { animate, utils } from "animejs";
import { ButtonLink, Button, Card, Eyebrow, Notice, PageHeader } from "@/components/ui";
import { RunResults } from "@/components/app/RunResults";
import { Tween } from "@/components/app/Tween";
import { Reel } from "@/components/ui/Reel";
import { prefersReducedMotion } from "@/lib/motion";
import { RunStatusBadge } from "@/components/app/StatusBadge";
import { api, errorMessage } from "@/components/app/api";
import { formatUsd, scopeLabel } from "@/components/app/format";
import type { ReviewRow, Run, RunSummary } from "@/lib/types";

const REFRESH_MS = 1500;
const POLL_MS = 3000;
const STALL_MS = 240_000;

type RunState = { run: Run; remaining: string[] };
type ResultsState = { run: Run; rows: ReviewRow[]; summary: RunSummary };

export function RunRunner({ runId }: { runId: string }) {
  const [run, setRun] = useState<Run | null>(null);
  const [remaining, setRemaining] = useState<string[]>([]);
  const [results, setResults] = useState<ResultsState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<"step" | "pause" | "cancel" | null>(null);
  const [stalled, setStalled] = useState(false);
  const barRef = useRef<HTMLDivElement>(null);
  const seeded = useRef(false);
  const lastFetch = useRef(0);
  const sent = useRef(0);
  const shown = useRef(0);
  const controls = useRef<HTMLDivElement>(null);
  const wasLive = useRef(false);
  const progress = useRef({ key: "", at: 0 });
  const ready = run !== null;
  const pct = run && run.n_total > 0 ? Math.round((run.n_done / run.n_total) * 100) : 0;

  useLayoutEffect(() => {
    const bar = barRef.current;
    if (!bar) return;
    if (!seeded.current) {
      seeded.current = true;
      utils.set(bar, { scaleX: 0 });
    }
    if (prefersReducedMotion()) {
      utils.set(bar, { scaleX: pct / 100 });
      return;
    }
    const anim = animate(bar, { scaleX: pct / 100, duration: 600, ease: "outExpo" });
    return () => void anim.pause();
  }, [ready, pct]);

  const apply = useCallback((data: RunState) => {
    const key = `${data.run.status}|${data.run.n_done}|${data.run.spent_usd}`;
    if (progress.current.key !== key) progress.current = { key, at: Date.now() };
    setStalled(data.run.status === "running" && Date.now() - progress.current.at > STALL_MS);
    setRun(data.run);
    setRemaining(data.remaining);
  }, []);

  const load = useCallback(async () => {
    try {
      apply(await api<RunState>(`/api/runs/${runId}`));
    } catch (e) {
      setError(errorMessage(e));
    }
  }, [runId, apply]);

  useEffect(() => {
    let active = true;
    api<RunState>(`/api/runs/${runId}`)
      .then((data) => {
        if (active) apply(data);
      })
      .catch((e: unknown) => {
        if (active) setError(errorMessage(e));
      });
    return () => {
      active = false;
    };
  }, [runId, apply]);

  const status = run?.status;
  useEffect(() => {
    if (status !== "running") return;
    const timer = window.setInterval(() => {
      api<RunState>(`/api/runs/${runId}`)
        .then(apply)
        .catch(() => undefined);
    }, POLL_MS);
    return () => window.clearInterval(timer);
  }, [status, runId, apply]);

  const doneCount = run?.n_done ?? 0;
  const live = status === "running";
  useEffect(() => {
    if (doneCount === 0) return;
    const wait = live ? Math.max(0, lastFetch.current + REFRESH_MS - Date.now()) : 0;
    const timer = window.setTimeout(() => {
      lastFetch.current = Date.now();
      const seq = ++sent.current;
      api<ResultsState>(`/api/runs/${runId}/results`)
        .then((data) => {
          if (seq < shown.current) return;
          shown.current = seq;
          setResults(data);
        })
        .catch((e: unknown) => {
          if (seq >= shown.current) setError(errorMessage(e));
        });
    }, wait);
    return () => window.clearTimeout(timer);
  }, [live, doneCount, runId]);

  useEffect(() => {
    const justEnded = wasLive.current && !live;
    wasLive.current = live;
    if (!justEnded) return;
    if (document.activeElement && document.activeElement !== document.body) return;
    controls.current?.querySelector<HTMLElement>("a, button")?.focus();
  }, [live]);

  async function act(kind: "step" | "pause" | "cancel") {
    if (busy) return;
    if (kind === "cancel" && !window.confirm("Cancel this run? Tasks that have not finished will not run.")) return;
    setBusy(kind);
    setError(null);
    try {
      await api(`/api/runs/${runId}/${kind}`, { method: "POST" });
      await load();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(null);
    }
  }

  if (!run) {
    return error ? <Notice tone="bad">{error}</Notice> : <p className="text-sm text-mute">Loading run...</p>;
  }

  const total = run.n_total;
  const capReached = run.error === "budget cap reached";
  const isTerminal = run.status === "cancelled" || run.status === "failed";
  const driven = live && !stalled;
  const canRun = remaining.length > 0 && !isTerminal && !capReached && !driven;

  return (
    <>
      <PageHeader
        title={run.name}
        lead={`${run.model_id}, ${scopeLabel(run.scope)}`}
        actions={
          <div className="flex items-center gap-3">
            <RunStatusBadge status={stalled ? "paused" : run.status} />
          </div>
        }
      />

      <div className="space-y-6">
        {error ? <Notice tone="bad">{error}</Notice> : null}
        {run.status === "failed" ? (
          <Notice tone="bad">The run stopped. {run.error ?? "The model provider rejected the request."}</Notice>
        ) : null}
        {run.status === "paused" && run.error && !capReached ? <Notice tone="warn">{run.error}</Notice> : null}
        {capReached ? (
          <Notice tone="warn">
            The spend cap was reached at {formatUsd(run.spent_usd)}. Start a new run with a higher cap to continue.
          </Notice>
        ) : null}
        {run.status === "cancelled" ? <Notice>This run was cancelled.</Notice> : null}

        <Card className="p-6">
          <div className="grid gap-6 sm:grid-cols-2 sm:gap-12">
            <div>
              <Eyebrow>Tasks done</Eyebrow>
              <p className="tabnum font-display mt-2 text-4xl">
                <Reel value={String(run.n_done)} />
                <span className="text-mute"> of {total}</span>
              </p>
            </div>
            <div>
              <Eyebrow>Spend vs cap</Eyebrow>
              <p className="tabnum font-display mt-2 text-4xl">
                <Tween value={run.spent_usd} format={formatUsd} />
                <span className="text-mute"> of {formatUsd(run.max_usd)}</span>
              </p>
            </div>
          </div>
          <div ref={controls} className="mt-6 flex flex-wrap gap-3">
            {driven ? (
              <Button variant="secondary" onClick={() => act("pause")} disabled={busy !== null}>
                {busy === "pause" ? "Pausing..." : "Pause"}
              </Button>
            ) : canRun ? (
              <Button onClick={() => act("step")} disabled={busy !== null}>
                {busy === "step" ? "Starting..." : run.n_done === 0 ? "Start run" : "Resume run"}
              </Button>
            ) : null}
            {!isTerminal && run.status !== "done" ? (
              <Button variant="secondary" onClick={() => act("cancel")} disabled={busy !== null}>
                {busy === "cancel" ? "Cancelling..." : "Cancel run"}
              </Button>
            ) : null}
            {run.n_done > 0 ? (
              <ButtonLink href={`/app/runs/${runId}/report`} variant="secondary">
                Generate report
              </ButtonLink>
            ) : null}
          </div>

          <div
            role="progressbar"
            aria-label="Run progress"
            aria-valuemin={0}
            aria-valuemax={total}
            aria-valuenow={run.n_done}
            className="mt-6 h-1.5 overflow-hidden rounded-full bg-surface-3"
          >
            <div ref={barRef} className="h-full origin-left rounded-full bg-ink" />
          </div>

          {driven ? (
            <p className="mt-4 text-sm text-mute">
              Running on the server. You can close this tab: finished tasks are saved and this page catches up when you
              return. Pause stops after the batch in flight.
            </p>
          ) : stalled ? (
            <p className="mt-4 text-sm text-mute">No progress for a few minutes. Resume run to restart it.</p>
          ) : run.status === "paused" && !capReached ? (
            <p className="mt-4 text-sm text-mute">Paused. Resume run to continue.</p>
          ) : null}
        </Card>

        {run.n_done > 0 ? (
          results ? (
            <>
              {remaining.length > 0 ? (
                <Notice>
                  Partial results: {results.rows.length} of {total} tasks finished so far.
                </Notice>
              ) : null}
              <RunResults rows={results.rows} summary={results.summary} />
            </>
          ) : (
            <p className="text-sm text-mute">Loading results...</p>
          )
        ) : null}
      </div>
    </>
  );
}
