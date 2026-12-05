"use client";

import Image from "next/image";
import { useMemo, useState } from "react";
import { Badge, Card, Select, Stat } from "@/components/ui";
import { ReviewDialog } from "@/components/app/ReviewDialog";
import { TierChart } from "@/components/app/TierChart";
import { formatInterval, formatPct, formatUsd } from "@/components/app/format";
import type { ReviewRow, RunSummary, Tier } from "@/lib/types";

const tierLabel: Record<Tier, string> = { easy: "Easy", frontier: "Frontier", beyond: "Beyond" };
const tierOrder: Tier[] = ["easy", "frontier", "beyond"];

export function RunResults({ rows, summary }: { rows: ReviewRow[]; summary: RunSummary }) {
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
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat
          label="Overall accuracy"
          value={formatPct(summary.overall.p)}
          sub={`${summary.correct} of ${summary.n} correct. 95% interval ${formatInterval(summary.overall)}.`}
        />
        {tierOrder.map((name) => {
          const item = tiers.get(name);
          return (
            <Stat
              key={name}
              label={`${tierLabel[name]} accuracy`}
              value={item && item.n > 0 ? formatPct(item.acc.p) : "—"}
              sub={item && item.n > 0 ? `${item.correct} of ${item.n}. 95% interval ${formatInterval(item.acc)}.` : "No finished tasks"}
            />
          );
        })}
      </div>

      <Card>
        <h2 className="font-display text-xl">Accuracy by tier</h2>
        <figure className="mt-4">
          <TierChart tiers={summary.tiers} />
          <figcaption className="mt-3 text-xs text-mute">
            Dark dot and bar: this run&apos;s accuracy with a 95% interval. Teal and amber dashed ticks: the mean
            predicted accuracy for the two reference models. These predictions are estimates from the benchmark, not
            measured in this run.
          </figcaption>
        </figure>
      </Card>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <h2 className="font-display text-xl">Twin consistency</h2>
          <p className="mt-2 text-sm text-mute">
            A model that reads valves changes its answer when one valve flips. Twin pairs show whether it does.
          </p>
          {twins && twins.pairs > 0 ? (
            <dl className="tabnum mt-4 grid grid-cols-2 gap-3 text-sm">
              <dt className="text-mute">Pairs</dt>
              <dd className="text-right">{twins.pairs}</dd>
              <dt className="text-mute">Right on both</dt>
              <dd className="text-right">{twins.bothRight}</dd>
              <dt className="text-mute">Wrong on both</dt>
              <dd className="text-right">{twins.bothWrong}</dd>
              <dt className="text-mute">Right on main only</dt>
              <dd className="text-right">{twins.mainOnly}</dd>
              <dt className="text-mute">Right on twin only</dt>
              <dd className="text-right">{twins.twinOnly}</dd>
              <dt className="text-mute">Exact McNemar p</dt>
              <dd className="text-right">{twins.mcnemarP.toFixed(3)}</dd>
            </dl>
          ) : (
            <p className="mt-4 text-sm text-mute">No twin pairs have finished yet.</p>
          )}
        </Card>

        <Card>
          <h2 className="font-display text-xl">Cost, tokens and failures</h2>
          <dl className="tabnum mt-4 grid grid-cols-2 gap-3 text-sm">
            <dt className="text-mute">Cost</dt>
            <dd className="text-right">{formatUsd(summary.costUsd)}</dd>
            <dt className="text-mute">Prompt tokens</dt>
            <dd className="text-right">{summary.promptTokens.toLocaleString("en-GB")}</dd>
            <dt className="text-mute">Completion tokens</dt>
            <dd className="text-right">{summary.completionTokens.toLocaleString("en-GB")}</dd>
            <dt className="text-mute">Median latency</dt>
            <dd className="text-right">
              {summary.medianLatencyMs == null ? "—" : `${Math.round(summary.medianLatencyMs)} ms`}
            </dd>
            <dt className="text-mute">Parse failures</dt>
            <dd className="text-right">{summary.parseFails}</dd>
            <dt className="text-mute">Errors</dt>
            <dd className="text-right">{summary.errors}</dd>
          </dl>
          {summary.tierOrderOk !== null ? (
            <p className="mt-4 text-xs text-mute">
              Tier order {summary.tierOrderOk ? "matches" : "does not match"} the reference models in this run.
            </p>
          ) : null}
        </Card>
      </div>

      <section aria-labelledby="task-table-title" className="space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <h2 id="task-table-title" className="font-display text-xl">
            Tasks
          </h2>
          <div className="grid w-full grid-cols-1 gap-3 sm:w-auto sm:grid-cols-3">
            <label className="block text-xs text-mute">
              Tier
              <Select value={tier} onChange={(e) => setTier(e.target.value as "all" | Tier)} className="mt-1">
                <option value="all">All tiers</option>
                {tierOrder.map((name) => (
                  <option key={name} value={name}>
                    {tierLabel[name]}
                  </option>
                ))}
              </Select>
            </label>
            <label className="block text-xs text-mute">
              Answer
              <Select
                value={outcome}
                onChange={(e) => setOutcome(e.target.value as "all" | "right" | "wrong")}
                className="mt-1"
              >
                <option value="all">Correct and wrong</option>
                <option value="right">Correct only</option>
                <option value="wrong">Wrong only</option>
              </Select>
            </label>
            <label className="block text-xs text-mute">
              Twin
              <Select value={twin} onChange={(e) => setTwin(e.target.value as "all" | "twins" | "other")} className="mt-1">
                <option value="all">All tasks</option>
                <option value="twins">Twin tasks</option>
                <option value="other">Not twin tasks</option>
              </Select>
            </label>
          </div>
        </div>

        <p className="text-xs text-mute">
          Showing {filtered.length} of {rows.length} tasks. Select a row to review the image, both answers and the
          model&apos;s reply.
        </p>

        <div className="overflow-x-auto rounded-xl border border-line bg-card">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="border-b border-line text-xs uppercase tracking-wide text-mute">
              <tr>
                <th scope="col" className="px-4 py-3 font-medium">Task</th>
                <th scope="col" className="px-4 py-3 font-medium">Tier</th>
                <th scope="col" className="px-4 py-3 font-medium">Parameters</th>
                <th scope="col" className="px-4 py-3 font-medium">Result</th>
                <th scope="col" className="px-4 py-3 font-medium">Parsed answer and stored answer</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((row) => (
                <tr
                  key={row.task_id}
                  onClick={() => setOpenId(row.task_id)}
                  className="cursor-pointer border-b border-line last:border-0 hover:bg-paper"
                >
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      onClick={() => setOpenId(row.task_id)}
                      className="flex items-center gap-3 rounded text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
                    >
                      <Image
                        src={row.image}
                        alt=""
                        width={72}
                        height={48}
                        className="h-12 w-18 rounded border border-line bg-white object-cover"
                      />
                      <span className="font-mono text-xs">{row.task_id}</span>
                    </button>
                  </td>
                  <td className="px-4 py-3">{tierLabel[row.tier]}</td>
                  <td className="tabnum px-4 py-3 text-xs">
                    {row.params.n_pipes} pipes, crossing {row.params.crossing_rate}, degradation{" "}
                    {row.params.degradation}
                  </td>
                  <td className="px-4 py-3">
                    <Badge tone={row.correct ? "good" : "bad"}>{row.correct ? "Correct" : "Wrong"}</Badge>
                    {row.parse_fail ? <span className="ml-2 text-xs text-warn">Unreadable</span> : null}
                  </td>
                  <td className="px-4 py-3 text-xs">
                    <div>
                      <span className="text-mute">Model: </span>
                      {row.parsed ? row.parsed.join(", ") : "no answer"}
                    </div>
                    <div className="mt-1">
                      <span className="text-mute">Stored: </span>
                      {row.answer.join(", ")}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <ReviewDialog row={open} rows={rows} onClose={() => setOpenId(null)} onOpen={setOpenId} />
    </div>
  );
}
