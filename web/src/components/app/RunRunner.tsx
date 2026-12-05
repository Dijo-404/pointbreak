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
import type { ReviewRow, Run, RunSummary, StepResponse } from "@/lib/types";

const CONCURRENCY = 3;
const REFRESH_MS = 1500;
const STOP_STATUSES: ReadonlySet<Run["status"]> = new Set(["paused", "failed", "cancelled"]);

type RunState = { run: Run; remaining: string[] };
type ResultsState = { run: Run; rows: ReviewRow[]; summary: RunSummary };

export function RunRunner({ runId }: { runId: string }) {
  const [run, setRun] = useState<Run | null>(null);
  const [remaining, setRemaining] = useState<string[]>([]);
  const [failures, setFailures] = useState<Record<string, string>>({});
  const [results, setResults] = useState<ResultsState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const [pausedByUser, setPausedByUser] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const stopRef = useRef(false);
  const busyRef = useRef(false);
  const barRef = useRef<HTMLDivElement>(null);
  const seeded = useRef(false);
  const lastFetch = useRef(0);
  const sent = useRef(0);
  const shown = useRef(0);
  const controls = useRef<HTMLDivElement>(null);
  const ended = useRef(false);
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

  const load = useCallback(async () => {
    try {
      const data = await api<RunState>(`/api/runs/${runId}`);
      setRun(data.run);
      setRemaining(data.remaining);
    } catch (e) {
      setError(errorMessage(e));
    }
  }, [runId]);

  useEffect(() => {
    let active = true;
    api<RunState>(`/api/runs/${runId}`)
      .then((data) => {
        if (!active) return;
        setRun(data.run);
        setRemaining(data.remaining);
      })
      .catch((e: unknown) => {
        if (active) setError(errorMessage(e));
      });
    return () => {
      active = false;
    };
  }, [runId]);

  const doneCount = run?.n_done ?? 0;
  useEffect(() => {
    if (doneCount === 0) return;
    const wait = running ? Math.max(0, lastFetch.current + REFRESH_MS - Date.now()) : 0;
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
  }, [running, doneCount, runId]);

  useEffect(() => {
    if (running || !ended.current) return;
    ended.current = false;
    if (document.activeElement && document.activeElement !== document.body) return;
    controls.current?.querySelector<HTMLElement>("a, button")?.focus();
  }, [running, run]);

  async function start() {
    if (busyRef.current) return;
    busyRef.current = true;
    stopRef.current = false;
    setRunning(true);
    setPausedByUser(false);
    setError(null);
    setFailures({});

    const queue = [...remaining];
    const failed: Record<string, string> = {};

    const worker = async () => {
      while (!stopRef.current) {
        const taskId = queue.shift();
        if (!taskId) return;
        try {
          const step = await api<StepResponse>(`/api/runs/${runId}/step`, {
            method: "POST",
            body: JSON.stringify({ taskIds: [taskId] }),
          });
          const finished = new Set(step.done.map((item) => item.taskId));
          setRun(step.run);
          setRemaining((prev) => prev.filter((id) => !finished.has(id)));
          for (const item of step.failed) failed[item.taskId] = item.error;
          if (STOP_STATUSES.has(step.run.status)) {
            stopRef.current = true;
            if (step.run.error) setError(step.run.error);
          }
        } catch (e) {
          failed[taskId] = errorMessage(e);
          stopRef.current = true;
        }
        setFailures({ ...failed });
      }
    };

    await Promise.all(Array.from({ length: CONCURRENCY }, worker));
    busyRef.current = false;
    ended.current = true;
    setRunning(false);
    await load();
  }

  async function cancel() {
    if (cancelling) return;
    if (!window.confirm("Cancel this run? Tasks that have not finished will not run.")) return;
    setCancelling(true);
    stopRef.current = true;
    try {
      await api(`/api/runs/${runId}/cancel`, { method: "POST" });
      await load();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setCancelling(false);
    }
  }

  if (!run) {
    return error ? <Notice tone="bad">{error}</Notice> : <p className="text-sm text-mute">Loading run...</p>;
  }

  const total = run.n_total;
  const capReached = run.error === "budget cap reached";
  const isTerminal = run.status === "cancelled" || run.status === "failed";
  const canRun = remaining.length > 0 && !isTerminal && !capReached;
  const failedIds = Object.keys(failures);
  const stalled = run.status === "running" && !running;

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
            {running ? (
              <Button
                variant="secondary"
                onClick={() => {
                  stopRef.current = true;
                  setPausedByUser(true);
                }}
              >
                Pause
              </Button>
            ) : canRun ? (
              <Button onClick={start} disabled={cancelling}>
                {run.n_done === 0 ? "Start run" : "Resume run"}
              </Button>
            ) : null}
            {!isTerminal && run.status !== "done" ? (
              <Button variant="secondary" onClick={cancel} disabled={cancelling}>
                {cancelling ? "Cancelling..." : "Cancel run"}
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

          {running ? (
            <p className="mt-4 text-sm text-mute">
              Running in this tab. Keep it open. Finished tasks are saved on the server. If the tab closes or reloads,
              the run pauses and Resume run continues it.
            </p>
          ) : stalled ? (
            <p className="mt-4 text-sm text-mute">
              {pausedByUser
                ? "Paused. Resume run to continue."
                : "This run stopped when its tab closed. Resume run to continue."}
            </p>
          ) : null}
        </Card>

        {!running && failedIds.length > 0 ? (
          <Card>
            <h2 className="font-display text-xl">Failed tasks</h2>
            <ul className="mt-3 space-y-1 text-sm">
              {failedIds.map((id) => (
                <li key={id}>
                  <span className="font-mono text-xs">{id}</span>: <span className="text-bad">{failures[id]}</span>
                </li>
              ))}
            </ul>
            {canRun ? (
              <div className="mt-4">
                <Button variant="secondary" onClick={start}>
                  Retry failed tasks
                </Button>
              </div>
            ) : null}
          </Card>
        ) : null}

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
