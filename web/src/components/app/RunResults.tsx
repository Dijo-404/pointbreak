"use client";

import Image from "next/image";
import { useMemo, useState } from "react";
import { Badge, Button, Card, EvidenceTag, Fig, Field, Select, Stat } from "@/components/ui";
import { Reel } from "@/components/ui/Reel";
import { Stagger } from "@/components/app/Enter";
import { PublishCard } from "@/components/app/Publish";
import { ReviewDialog } from "@/components/app/ReviewDialog";
import { TierChart } from "@/components/app/TierChart";
import { saveText } from "@/components/data/download";
import { formatInterval, formatPct, formatUsd } from "@/components/app/format";
import { resultsCsv } from "@/lib/csv";
import type { ReviewRow, RunSummary, Tier } from "@/lib/types";

const tierLabel: Record<Tier, string> = { easy: "Easy", frontier: "Frontier", beyond: "Beyond" };
const tierOrder: Tier[] = ["easy", "frontier", "beyond"];

export function RunResults({ rows, summary, shared = false }: { rows: ReviewRow[]; summary: RunSummary; shared?: boolean }) {
  const [tier, setTier] = useState<"all" | Tier>("all");
  const [outcome, setOutcome] = useState<"all" | "right" | "wrong">("all");
  const [twin, setTwin] = useState<"all" | "twins" | "other">("all");
  const [openId, setOpenId] = useState<string | null>(null);

  const open = rows.find((row) => row.task_id === openId) ?? null;
  const filtered = useMemo(
    () =>
      rows.filter(
        (row) =>
          (tier === "all" || row.tier === tier) &&
          (outcome === "all" || (outcome === "right") === row.correct) &&
          (twin === "all" || (twin === "twins") === (row.twin_of !== null)),
      ),
    [rows, tier, outcome, twin],
  );

  const tiers = new Map(summary.tiers.map((item) => [item.tier, item]));
  const twins = summary.twins;

  return (
    <div className="space-y-8">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat
          label="Overall accuracy"
          value={<span className="text-yours"><Reel value={formatPct(summary.overall.p)} /></span>}
          sub={`${summary.correct} of ${summary.n} correct. 95% interval ${formatInterval(summary.overall)}.`}
        />
        {tierOrder.map((name) => {
          const item = tiers.get(name);
          return (
            <Stat
              key={name}
              label={`${tierLabel[name]} accuracy`}
              value={<Reel value={item && item.n > 0 ? formatPct(item.acc.p) : "—"} />}
              sub={item && item.n > 0 ? `${item.correct} of ${item.n}. 95% interval ${formatInterval(item.acc)}.` : "No finished tasks"}
            />
          );
        })}
      </div>

      <Card className="p-6">
        <Fig>Accuracy by tier</Fig>
        <figure className="mt-6">
          <TierChart tiers={summary.tiers} />
          <ul className="mt-5 flex flex-wrap gap-x-6 gap-y-3 text-xs text-mute">
            <li className="flex items-center gap-2">
              <span aria-hidden="true" className="h-2.5 w-2.5 rounded-full bg-yours" />
              This run, with 95% interval
              <EvidenceTag kind="measured" />
            </li>
            <li className="flex items-center gap-2">
              <span aria-hidden="true" className="w-5 border-t-2 border-dashed border-haiku" />
              Haiku, mean predicted accuracy
              <EvidenceTag kind="predicted" />
            </li>
            <li className="flex items-center gap-2">
              <span aria-hidden="true" className="w-5 border-t-2 border-dashed border-luna" />
              Luna, mean predicted accuracy
              <EvidenceTag kind="predicted" />
            </li>
          </ul>
          <figcaption className="mt-4 text-xs text-mute">
            Predicted values are estimates from the benchmark, not measured in this run.
          </figcaption>
        </figure>
      </Card>

      <div className="grid gap-6 md:grid-cols-2">
        <Card className="p-6">
          <Fig>Twin consistency</Fig>
          <p className="mt-4 text-sm text-mute">
            A model that reads valves changes its answer when one valve flips. Twin pairs show whether it does.
          </p>
          {twins && twins.pairs > 0 ? (
            <dl className="tabnum mt-4 divide-y divide-line text-sm">
              <div className="flex justify-between py-2">
                <dt className="text-mute">Pairs</dt>
                <dd>{twins.pairs}</dd>
              </div>
              <div className="flex justify-between py-2">
                <dt className="text-mute">Right on both</dt>
                <dd>{twins.bothRight}</dd>
              </div>
              <div className="flex justify-between py-2">
                <dt className="text-mute">Wrong on both</dt>
                <dd>{twins.bothWrong}</dd>
              </div>
              <div className="flex justify-between py-2">
                <dt className="text-mute">Right on main only</dt>
                <dd>{twins.mainOnly}</dd>
              </div>
              <div className="flex justify-between py-2">
                <dt className="text-mute">Right on twin only</dt>
                <dd>{twins.twinOnly}</dd>
              </div>
              <div className="flex justify-between py-2">
                <dt className="text-mute">Exact McNemar p</dt>
                <dd>{twins.mcnemarP.toFixed(3)}</dd>
              </div>
            </dl>
          ) : (
            <p className="mt-4 text-sm text-mute">No twin pairs have finished yet.</p>
          )}
        </Card>

        <Card className="p-6">
          <Fig>{shared ? "Failures" : "Cost, tokens and failures"}</Fig>
          <Stagger as="dl" className="tabnum mt-4 divide-y divide-line text-sm">
            {shared ? null : (
            <>
            <div className="flex justify-between py-2">
              <dt className="text-mute">Cost</dt>
              <dd>{formatUsd(summary.costUsd)}</dd>
            </div>
            <div className="flex justify-between py-2">
              <dt className="text-mute">Prompt tokens</dt>
              <dd>{summary.promptTokens.toLocaleString("en-GB")}</dd>
            </div>
            <div className="flex justify-between py-2">
              <dt className="text-mute">Completion tokens</dt>
              <dd>{summary.completionTokens.toLocaleString("en-GB")}</dd>
            </div>
            <div className="flex justify-between py-2">
              <dt className="text-mute">Median latency</dt>
              <dd>{summary.medianLatencyMs == null ? "—" : `${Math.round(summary.medianLatencyMs)} ms`}</dd>
            </div>
            </>
            )}
            <div className="flex justify-between py-2">
              <dt className="text-mute">Parse failures</dt>
              <dd>{summary.parseFails}</dd>
            </div>
            <div className="flex justify-between py-2">
              <dt className="text-mute">Errors</dt>
              <dd>{summary.errors}</dd>
            </div>
          </Stagger>
          {summary.tierOrderOk !== null ? (
            <p className="mt-4 text-xs text-mute">
              Tier order {summary.tierOrderOk ? "matches" : "does not match"} the reference models in this run.
            </p>
          ) : null}
        </Card>
      </div>

      <PublishCard />

      <section aria-labelledby="task-table-title" className="space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="flex items-center gap-4">
            <h2 id="task-table-title" className="font-display text-2xl">
              Tasks
            </h2>
            <Button
              variant="secondary"
              onClick={() => saveText(`pointbreak-${rows[0]?.run_id ?? "run"}.csv`, resultsCsv(rows), "text/csv")}
            >
              Download CSV
            </Button>
          </div>
          <div className="grid w-full grid-cols-1 gap-3 sm:w-auto sm:grid-cols-3">
            <Field label="Tier">
              <Select id="run-filter-tier" value={tier} onChange={(e) => setTier(e.target.value as "all" | Tier)}>
                <option value="all">All tiers</option>
                {tierOrder.map((name) => (
                  <option key={name} value={name}>
                    {tierLabel[name]}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Answer">
              <Select value={outcome} onChange={(e) => setOutcome(e.target.value as "all" | "right" | "wrong")}>
                <option value="all">Correct and wrong</option>
                <option value="right">Correct only</option>
                <option value="wrong">Wrong only</option>
              </Select>
            </Field>
            <Field label="Twin">
              <Select value={twin} onChange={(e) => setTwin(e.target.value as "all" | "twins" | "other")}>
                <option value="all">All tasks</option>
                <option value="twins">Twin tasks</option>
                <option value="other">Not twin tasks</option>
              </Select>
            </Field>
          </div>
        </div>

        <p className="text-xs text-mute">
          Showing {filtered.length} of {rows.length} tasks.
          {filtered.length > 0
            ? shared
              ? " Select a row to review the image and both answers. The owner keeps model replies private."
              : " Select a row to review the image, both answers and the model’s reply."
            : null}
        </p>
        <p className="text-xs text-mute lg:hidden">Scroll sideways to see every column.</p>

        <div className="overflow-x-auto rounded-xl border border-line bg-card">
          <table className="w-full min-w-[760px] text-left text-sm">
            <thead className="border-b border-line">
              <tr>
                <th scope="col" className="eyebrow px-4 py-3 font-normal">Task</th>
                <th scope="col" className="eyebrow px-4 py-3 font-normal">Tier</th>
                <th scope="col" className="eyebrow px-4 py-3 font-normal">Parameters</th>
                <th scope="col" className="eyebrow px-4 py-3 font-normal">Result</th>
                <th scope="col" className="eyebrow px-4 py-3 font-normal">Parsed answer and stored answer</th>
              </tr>
            </thead>
            <Stagger as="tbody">
              {filtered.map((row) => (
                <tr
                  key={row.task_id}
                  onClick={(event) => {
                    event.currentTarget.querySelector("button")?.focus();
                    setOpenId(row.task_id);
                  }}
                  className="cursor-pointer border-b border-line last:border-0 hover:bg-surface-2"
                >
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      data-cursor="Review task"
                      className="flex items-center gap-3 rounded text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink"
                    >
                      <Image
                        src={row.image}
                        alt=""
                        width={72}
                        height={48}
                        className="h-12 w-[72px] shrink-0 rounded border border-line bg-white object-cover"
                      />
                      <span className="whitespace-nowrap font-mono text-xs">{row.task_id}</span>
                    </button>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-mute">{tierLabel[row.tier]}</td>
                  <td className="tabnum min-w-[200px] px-4 py-3 font-mono text-xs text-mute">
                    {row.params.n_pipes} pipes, crossing {row.params.crossing_rate.toFixed(2)}, degradation{" "}
                    {row.params.degradation.toFixed(2)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3">
                    <Badge tone={row.correct ? "good" : "bad"}>{row.correct ? "Correct" : "Wrong"}</Badge>
                    {row.parse_fail ? <span className="ml-2 text-xs text-warn">Unreadable</span> : null}
                  </td>
                  <td className="px-4 py-3 text-xs">
                    <div>
                      <span className="text-mute">Model: </span>
                      <span className="text-yours">{row.parsed ? row.parsed.join(", ") : "no answer"}</span>
                    </div>
                    <div className="mt-1">
                      <span className="text-mute">Stored: </span>
                      {row.answer.join(", ")}
                    </div>
                  </td>
                </tr>
              ))}
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-sm text-mute">
                    <p>No tasks match these filters.</p>
                    <Button
                      variant="secondary"
                      className="mt-3"
                      onClick={() => {
                        setTier("all");
                        setOutcome("all");
                        setTwin("all");
                        document.getElementById("run-filter-tier")?.focus();
                      }}
                    >
                      Clear filters
                    </Button>
                  </td>
                </tr>
              ) : null}
            </Stagger>
          </table>
        </div>
      </section>

      <ReviewDialog row={open} rows={rows} shared={shared} onClose={() => setOpenId(null)} onOpen={setOpenId} />
    </div>
  );
}
