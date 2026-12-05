"use client";

import Image from "next/image";
import { useEffect, useRef, type KeyboardEvent, type MouseEvent } from "react";
import { Badge, Button } from "@/components/ui";
import { formatUsd } from "@/components/app/format";
import type { ReviewRow } from "@/lib/types";

type Props = {
  row: ReviewRow | null;
  rows: ReviewRow[];
  onClose: () => void;
  onOpen: (taskId: string) => void;
};

export function ReviewDialog({ row, rows, onClose, onOpen }: Props) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (row && !dialog.open) dialog.showModal();
    if (!row && dialog.open) dialog.close();
  }, [row]);

  const onBackdropClick = (event: MouseEvent<HTMLDialogElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const outside =
      event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom;
    if (outside) onClose();
  };

  const trapTab = (event: KeyboardEvent<HTMLDialogElement>) => {
    if (event.key !== "Tab") return;
    const stops = event.currentTarget.querySelectorAll<HTMLElement>("button, [tabindex='0']");
    const first = stops[0];
    const last = stops[stops.length - 1];
    const active = document.activeElement;
    if (event.shiftKey && (active === first || active === event.currentTarget)) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && active === last) {
      event.preventDefault();
      first.focus();
    }
  };

  return (
    <dialog
      ref={ref}
      onClose={onClose}
      onClick={onBackdropClick}
      onKeyDown={trapTab}
      aria-labelledby="review-title"
      className="m-auto w-[min(56rem,calc(100vw-2rem))] max-h-[90vh] overflow-auto rounded-xl border border-line bg-card p-0 text-ink backdrop:bg-paper/70"
    >
      {row ? <ReviewBody row={row} rows={rows} onOpen={onOpen} /> : null}
    </dialog>
  );
}

function ReviewBody({ row, rows, onOpen }: { row: ReviewRow; rows: ReviewRow[]; onOpen: (taskId: string) => void }) {
  const parsed = row.parsed ?? [];
  const missed = row.answer.filter((item) => !parsed.includes(item));
  const extra = parsed.filter((item) => !row.answer.includes(item));
  const twinOf = row.twin_of;
  const twinTask = rows.find((other) => other.twin_of === row.task_id)?.task_id ?? null;

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 id="review-title" className="font-display text-2xl">
            Task <span className="font-mono text-lg">{row.task_id}</span>
          </h2>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <Badge tone="accent">{row.tier[0].toUpperCase() + row.tier.slice(1)}</Badge>
            <Badge tone={row.correct ? "good" : "bad"}>{row.correct ? "Correct" : "Wrong"}</Badge>
          </div>
        </div>
        <form method="dialog">
          <Button variant="secondary" type="submit">
            Close
          </Button>
        </form>
      </div>

      <Image
        src={row.image}
        alt={`Pipe network image for task ${row.task_id}`}
        width={1200}
        height={800}
        sizes="(min-width: 768px) 900px, 100vw"
        className="h-auto w-full rounded-lg border border-line bg-white"
      />

      <p className="text-sm leading-relaxed">{row.question}</p>

      <div className="grid gap-6 md:grid-cols-2">
        <div>
          <h3 className="text-sm font-medium">Stored answer</h3>
          <ul className="mt-2 flex flex-wrap gap-2">
            {row.answer.map((item) => (
              <li key={`stored-${item}`}>
                <Badge tone={missed.includes(item) ? "bad" : "neutral"}>
                  {missed.includes(item) ? `${item} (missed)` : item}
                </Badge>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="text-sm font-medium text-yours">Model answer</h3>
          {row.parsed ? (
            <ul className="mt-2 flex flex-wrap gap-2">
              {parsed.map((item) => (
                <li key={`model-${item}`}>
                  <Badge tone={extra.includes(item) ? "warn" : "neutral"}>
                    {extra.includes(item) ? `${item} (extra)` : item}
                  </Badge>
                </li>
              ))}
              {parsed.length === 0 ? <li className="text-sm text-mute">None listed</li> : null}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-warn">The reply could not be read as an answer.</p>
          )}
        </div>
      </div>

      <div>
        <h3 className="text-sm font-medium">
          Model output <span className="font-normal text-mute">(model-written, unedited)</span>
        </h3>
        <pre
          tabIndex={0}
          aria-label="Model output"
          className="mt-2 max-h-72 overflow-auto whitespace-pre-wrap break-words rounded-lg border border-line bg-surface-2 p-3 font-mono text-xs leading-relaxed"
        >
          {row.response ?? "No reply stored."}
        </pre>
      </div>

      <dl className="tabnum grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
        <div>
          <dt className="text-mute">Cost</dt>
          <dd>{formatUsd(row.cost_usd)}</dd>
        </div>
        <div>
          <dt className="text-mute">Prompt tokens</dt>
          <dd>{row.prompt_tokens ?? "—"}</dd>
        </div>
        <div>
          <dt className="text-mute">Completion tokens</dt>
          <dd>{row.completion_tokens ?? "—"}</dd>
        </div>
        <div>
          <dt className="text-mute">Latency</dt>
          <dd>{row.latency_ms == null ? "—" : `${row.latency_ms} ms`}</dd>
        </div>
      </dl>
      {row.error ? <p className="text-sm text-bad">Error: {row.error}</p> : null}

      {twinOf || twinTask ? (
        <div className="flex flex-wrap gap-3 text-sm">
          {twinOf ? (
            rows.some((other) => other.task_id === twinOf) ? (
              <Button variant="secondary" onClick={() => onOpen(twinOf)}>
                Open twin task {twinOf}
              </Button>
            ) : (
              <span className="text-mute">Twin task {twinOf} is not in this run.</span>
            )
          ) : null}
          {twinTask ? (
            <Button variant="secondary" onClick={() => onOpen(twinTask)}>
              Open frontier twin {twinTask}
            </Button>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
