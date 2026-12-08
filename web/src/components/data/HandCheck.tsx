"use client";

import Image from "next/image";
import { useEffect, useState, useSyncExternalStore, type SetStateAction } from "react";
import { Badge, Button, Card, Input, Notice, Segmented, Stat, cx } from "@/components/ui";
import { handSheet, PROTOCOL, scoreHand, summarySheet, type Key, type Verdict, verdict } from "@/lib/handcheck";
import { saveText } from "./download";

export type HandTask = { id: string; tier: string; image: string };
export type SummarySection = { class: string; summary: string; tasks: string[] };

const HAND_KEY = "pointbreak.handcheck.v1";
const SUMMARY_KEY = "pointbreak.summary-audit.v1";

// Browser storage only. The server snapshot is null, so the first paint matches the static HTML.
function subscribe(notify: () => void) {
  window.addEventListener("storage", notify);
  return () => window.removeEventListener("storage", notify);
}

function useStored<T>(key: string, initial: T): [T, (next: SetStateAction<T>) => void] {
  const raw = useSyncExternalStore(
    subscribe,
    () => window.localStorage.getItem(key),
    () => null,
  );
  const value = raw === null ? initial : (JSON.parse(raw) as T);
  const set = (next: SetStateAction<T>) => {
    const out = typeof next === "function" ? (next as (prev: T) => T)(value) : next;
    window.localStorage.setItem(key, JSON.stringify(out));
    window.dispatchEvent(new Event("storage"));
  };
  return [value, set];
}

const shown = (a: string[]) => (a.length ? `ANSWER: ${a.join(", ")}` : "ANSWER: NONE");
const verdictText: Record<Verdict, string> = { match: "Match", mismatch: "No match", unscored: "Not scored" };

type HandState = { answers: Record<string, string>; notes: Record<string, string>; finished: boolean };

export function HandCheck({ tasks, sections }: { tasks: HandTask[]; sections: SummarySection[] }) {
  const [tab, setTab] = useState<"hand" | "summary">("hand");
  return (
    <div className="space-y-8">
      <Segmented
        label="Check"
        value={tab}
        onChange={setTab}
        options={[
          { value: "hand", label: `Hand trace (${tasks.length})` },
          { value: "summary", label: `Summary audit (${sections.reduce((s, c) => s + c.tasks.length, 0)})` },
        ]}
      />
      {tab === "hand" ? <HandTrace tasks={tasks} /> : <SummaryAudit sections={sections} />}
    </div>
  );
}

function HandTrace({ tasks }: { tasks: HandTask[] }) {
  const [state, setState] = useStored<HandState>(HAND_KEY, { answers: {}, notes: {}, finished: false });
  const [key, setKey] = useState<Key | null>(null);
  const [keyError, setKeyError] = useState(false);
  const answered = tasks.filter((t) => (state.answers[t.id] ?? "").trim()).length;

  useEffect(() => {
    if (!state.finished || key) return;
    fetch("/handcheck/key.json")
      .then((r) => {
        if (!r.ok) throw new Error(String(r.status));
        return r.json() as Promise<Key>;
      })
      .then(setKey)
      .catch(() => setKeyError(true));
  }, [state.finished, key]);

  const setAnswer = (id: string, text: string) => setState((s) => ({ ...s, answers: { ...s.answers, [id]: text } }));
  const setNote = (id: string, text: string) => setState((s) => ({ ...s, notes: { ...s.notes, [id]: text } }));
  const reset = () => {
    setKey(null);
    setKeyError(false);
    setState({ answers: {}, notes: {}, finished: false });
  };
  const result = key ? scoreHand(state.answers, key) : null;

  return (
    <div className="space-y-6">
      <Card className="space-y-3 text-sm">
        <p className="leading-relaxed">{PROTOCOL}</p>
        <p className="text-mute">
          Answers stay in this browser until you finish. Nothing is sent to the server. The benchmark page shows stored
          answers for these tasks, so trace these images before you open it.
        </p>
      </Card>

      {state.finished ? null : (
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p role="status" className="tabnum text-sm text-mute">
            {answered} of {tasks.length} answered
          </p>
          <Button onClick={() => setState((s) => ({ ...s, finished: true }))} disabled={answered === 0}>
            Finish and reveal
          </Button>
        </div>
      )}

      {state.finished ? (
        <section aria-labelledby="reveal" className="space-y-4">
          <h2 id="reveal" className="font-display text-2xl">Result</h2>
          {keyError ? (
            <Notice tone="bad">The answer key could not be loaded. Your answers are kept, so try again later.</Notice>
          ) : !result ? (
            <p className="text-sm text-mute">Loading the key.</p>
          ) : (
            <>
              <div className="grid gap-4 sm:grid-cols-3">
                <Stat label="Matches" value={`${result.matches} of ${result.scored}`} />
                <Stat label="Match rate" value={result.matchRate === null ? "None" : `${Math.round(result.matchRate * 100)}%`} />
                <Stat label="Not scored" value={String(result.unscored.length)} />
              </div>
              <div className="overflow-x-auto rounded-xl border border-line">
                <table className="tabnum w-full min-w-[32rem] text-left text-sm">
                  <caption className="sr-only">Your traced answer against the key, per task</caption>
                  <thead className="bg-surface-2 text-xs font-medium text-mute">
                    <tr>
                      <th scope="col" className="px-3 py-2.5 font-medium">Task</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">Your answer</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">Key</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">Result</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tasks.map((t) => {
                      const v = verdict(state.answers[t.id] ?? "", key?.[t.id] ?? []);
                      return (
                        <tr key={t.id} className="border-t border-line">
                          <td className="px-3 py-2.5 font-mono text-xs">{t.id}</td>
                          <td className="px-3 py-2.5 font-mono text-xs">{(state.answers[t.id] ?? "").trim() || "Blank"}</td>
                          <td className="px-3 py-2.5 font-mono text-xs">{shown(key?.[t.id] ?? [])}</td>
                          <td className="px-3 py-2.5">
                            <Badge tone={v === "match" ? "good" : v === "mismatch" ? "bad" : "neutral"}>{verdictText[v]}</Badge>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              <div className="flex flex-wrap gap-3">
                <Button
                  variant="secondary"
                  onClick={() => saveText("pointbreak-hand-check.md", handSheet(tasks, state.answers, key, state.notes), "text/markdown")}
                >
                  Download Markdown
                </Button>
                <Button variant="ghost" onClick={reset}>
                  Start again
                </Button>
              </div>
            </>
          )}
        </section>
      ) : null}

      <ol className="grid gap-4 sm:grid-cols-2">
        {tasks.map((t, i) => (
          <li key={t.id}>
            <Card className="flex flex-col gap-3">
              <div className="flex items-baseline justify-between gap-3">
                <h3 className="font-mono text-sm">
                  Task {i + 1} <span className="text-mute">{t.id}</span>
                </h3>
              </div>
              <Image
                src={t.image}
                alt={`Pipe-network image for task ${t.id}. Trace the water flow from the source.`}
                width={1024}
                height={1024}
                className="aspect-square w-full rounded-lg bg-white object-contain"
              />
              <label className="block">
                <span className="mb-1 block text-sm">Traced answer</span>
                <Input
                  value={state.answers[t.id] ?? ""}
                  onChange={(e) => setAnswer(t.id, e.target.value)}
                  placeholder="F1, F3 or NONE"
                  disabled={state.finished}
                  autoComplete="off"
                  spellCheck={false}
                />
              </label>
              <label className="block">
                <span className="mb-1 block text-sm text-mute">Notes (optional)</span>
                <Input
                  value={state.notes[t.id] ?? ""}
                  onChange={(e) => setNote(t.id, e.target.value)}
                  disabled={state.finished}
                  autoComplete="off"
                />
              </label>
            </Card>
          </li>
        ))}
      </ol>
    </div>
  );
}

type Marks = Record<string, "yes" | "no">;

function SummaryAudit({ sections }: { sections: SummarySection[] }) {
  const [marks, setMarks] = useStored<Marks>(SUMMARY_KEY, {});
  const boxes = sections.flatMap((s) => s.tasks);
  const matched = boxes.filter((id) => marks[id] === "yes").length;
  const flat = Object.fromEntries(boxes.map((id) => [id, marks[id] === "yes"]));
  const toggle = (id: string, value: "yes" | "no") =>
    setMarks((m) => {
      const next = { ...m };
      if (next[id] === value) delete next[id];
      else next[id] = value;
      return next;
    });

  return (
    <div className="space-y-10">
      <Notice>
        Each class summary was written by a model. Mark a task as matching when the summary describes what the image
        shows. The check is one box per task. {matched} of {boxes.length} marked as matching.
      </Notice>
      <div className="flex flex-wrap justify-end gap-3">
        <Button
          variant="secondary"
          onClick={() => saveText("pointbreak-summary-check.md", summarySheet(sections, flat), "text/markdown")}
        >
          Download Markdown
        </Button>
      </div>
      {sections.map((s) => (
        <section key={s.class} aria-labelledby={`class-${s.class}`} className="space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <h2 id={`class-${s.class}`} className="font-display text-xl">
              {s.class.replaceAll("_", " ")}
            </h2>
            <Badge tone="warn">Model-written</Badge>
          </div>
          <p className="max-w-3xl text-sm leading-relaxed">{s.summary}</p>
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {s.tasks.map((id) => (
              <li key={id}>
                <Card className="flex gap-4 p-4">
                  <Image src={`/benchmark/${id}.png`} alt={`Pipe-network image for task ${id}`} width={1024} height={1024} loading="lazy" className="size-28 shrink-0 rounded-lg bg-white object-contain" />
                  <div className="min-w-0 space-y-3">
                    <p className="wrap-anywhere font-mono text-xs">{id}</p>
                    <div className="flex flex-col gap-2" role="group" aria-label={`Does the summary match task ${id}`}>
                      {(["yes", "no"] as const).map((v) => (
                        <button
                          key={v}
                          type="button"
                          aria-pressed={marks[id] === v}
                          onClick={() => toggle(id, v)}
                          className={cx(
                            "min-h-10 rounded-md border px-3 text-left text-sm transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink",
                            marks[id] === v ? "border-ink bg-ink text-paper" : "border-line bg-card text-mute hover:text-ink",
                          )}
                        >
                          {v === "yes" ? "Matches the image" : "Does not match"}
                        </button>
                      ))}
                    </div>
                  </div>
                </Card>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
