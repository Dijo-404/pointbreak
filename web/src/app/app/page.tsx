import type { Metadata } from "next";
import Link from "next/link";
import { ButtonLink, Eyebrow, Fig, Frame, PageHeader, Stat } from "@/components/ui";
import { RunStatusBadge } from "@/components/app/StatusBadge";
import { PublishToggle } from "@/components/app/Publish";
import { Grow, Stagger } from "@/components/app/Enter";
import { Reel } from "@/components/ui/Reel";
import { formatDate, formatPct, formatUsd, scopeLabel } from "@/components/app/format";
import { getReviewRows, listRuns } from "@/lib/runs";
import { summarizeRun } from "@/lib/summary";

export const metadata: Metadata = { title: "Runs | Pointbreak" };

const stretch =
  "rounded-sm after:absolute after:inset-0 after:content-[''] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink";

export default async function RunsPage() {
  const runs = await listRuns();
  const finished = runs.filter((run) => run.status === "done");

  const accuracy = new Map<string, number | null>();
  await Promise.all(
    finished.map(async (run) => {
      const summary = summarizeRun(run, await getReviewRows(run.id));
      accuracy.set(run.id, summary.n > 0 ? summary.overall.p : null);
    }),
  );

  const spent = runs.reduce((sum, run) => sum + run.spent_usd, 0);
  const values = [...accuracy.values()].filter((value): value is number => value !== null);
  const best = values.length > 0 ? Math.max(...values) : null;

  return (
    <>
      <PageHeader
        title="Runs"
        lead="Each run asks one model the same pipe-network questions and scores its answers. Publish a finished run to share it on the community page."
        actions={<ButtonLink href="/app/runs/new">New run</ButtonLink>}
      />

      <div className="mb-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Runs" value={<Reel value={String(runs.length)} />} />
        <Stat label="Finished" value={<Reel value={String(finished.length)} />} />
        <Stat label="Spent" value={<Reel value={formatUsd(spent)} />} />
        <Stat label="Best finished run" value={<Reel value={formatPct(best)} />} sub="Overall accuracy" />
      </div>

      {runs.length === 0 ? (
        <Frame className="p-8 sm:p-10">
          <h2 className="font-display text-2xl">Three steps to your first report</h2>
          <ol className="mt-8 grid gap-8 sm:grid-cols-3">
            <li>
              <Eyebrow>Step 1</Eyebrow>
              <p className="mt-2 font-medium">Add a key</p>
              <p className="mt-1 text-sm text-mute">
                Add an OpenRouter key on the{" "}
                <Link href="/app/keys" className="text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink">
                  Keys page
                </Link>
                .
              </p>
            </li>
            <li>
              <Eyebrow>Step 2</Eyebrow>
              <p className="mt-2 font-medium">Start a run</p>
              <p className="mt-1 text-sm text-mute">
                Pick a model and a scope. Quick takes a few minutes. Full covers all 80 tasks.
              </p>
            </li>
            <li>
              <Eyebrow>Step 3</Eyebrow>
              <p className="mt-2 font-medium">Read the report</p>
              <p className="mt-1 text-sm text-mute">
                Results show accuracy by tier, twin consistency and every answer you can review.
              </p>
            </li>
          </ol>
          <div className="mt-10 border-t border-line pt-6">
            <Fig>Your runs will appear in a table here</Fig>
          </div>
        </Frame>
      ) : (
        <>
          <Stagger as="ul" className="divide-y divide-line rounded-xl border border-line bg-card sm:hidden">
            {runs.map((run) => {
              const acc = accuracy.get(run.id) ?? null;
              return (
                <li key={run.id} className="relative space-y-2 p-4 hover:bg-surface-2 focus-within:bg-surface-2">
                  <Link
                    href={`/app/runs/${run.id}`}
                    className={`wrap-anywhere font-medium text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink ${stretch}`}
                  >
                    {run.name}
                  </Link>
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-2 text-xs text-mute">
                    <RunStatusBadge status={run.status} />
                    <span className="font-mono">{run.model_id}</span>
                    <span>{scopeLabel(run.scope)}</span>
                  </div>
                  <p className="tabnum text-xs text-mute">
                    Accuracy {acc == null ? "—" : formatPct(acc)}, spent {formatUsd(run.spent_usd)}, {formatDate(run.created_at)}
                  </p>
                  {run.status === "done" ? <PublishToggle runId={run.id} initial={run.public} name={run.name} /> : null}
                </li>
              );
            })}
          </Stagger>

          <div className="hidden overflow-x-auto rounded-xl border border-line bg-card sm:block">
            <table className="w-full text-left text-sm lg:min-w-[860px]">
              <thead className="border-b border-line">
                <tr>
                  <th scope="col" className="eyebrow px-4 py-3 font-normal">Name</th>
                  <th scope="col" className="eyebrow hidden px-4 py-3 font-normal lg:table-cell">Model</th>
                  <th scope="col" className="eyebrow hidden px-4 py-3 font-normal lg:table-cell">Scope</th>
                  <th scope="col" className="eyebrow px-4 py-3 font-normal">Status</th>
                  <th scope="col" className="eyebrow px-4 py-3 text-right font-normal">Accuracy</th>
                  <th scope="col" className="eyebrow px-4 py-3 text-right font-normal">Spent</th>
                  <th scope="col" className="eyebrow px-4 py-3 font-normal">Date</th>
                  <th scope="col" className="eyebrow px-4 py-3 font-normal">Public</th>
                </tr>
              </thead>
              <Stagger as="tbody">
                {runs.map((run, index) => {
                  const acc = accuracy.get(run.id) ?? null;
                  return (
                    <tr
                      key={run.id}
                      className="relative border-b border-line last:border-0 hover:bg-surface-2 focus-within:bg-surface-2"
                    >
                      <td className="min-w-[160px] max-w-[320px] px-4 py-3">
                        <Link
                          href={`/app/runs/${run.id}`}
                          title={run.name}
                          className={`inline-block max-w-full truncate align-bottom font-medium text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink ${stretch}`}
                        >
                          {run.name}
                        </Link>
                        <span className="mt-1 block truncate font-mono text-xs text-mute lg:hidden">{run.model_id}</span>
                      </td>
                      <td className="hidden whitespace-nowrap px-4 py-3 font-mono text-xs text-mute lg:table-cell">
                        {run.model_id}
                      </td>
                      <td className="hidden whitespace-nowrap px-4 py-3 text-mute lg:table-cell">{scopeLabel(run.scope)}</td>
                      <td className="px-4 py-3">
                        <RunStatusBadge status={run.status} />
                      </td>
                      <td className="px-4 py-3">
                        {acc == null ? (
                          <span className="block text-right text-mute">—</span>
                        ) : (
                          <div className="flex items-center justify-end gap-3">
                            <span className="tabnum">{formatPct(acc)}</span>
                            <span aria-hidden="true" className="h-1 w-16 overflow-hidden rounded-full bg-surface-3">
                              <Grow className="h-full rounded-full bg-yours" style={{ width: `${acc * 100}%` }} delay={200 + index * 40} />
                            </span>
                          </div>
                        )}
                      </td>
                      <td className="tabnum px-4 py-3 text-right">{formatUsd(run.spent_usd)}</td>
                      <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-mute">{formatDate(run.created_at)}</td>
                      <td className="whitespace-nowrap px-4 py-3">
                        {run.status === "done" ? (
                          <PublishToggle runId={run.id} initial={run.public} name={run.name} />
                        ) : (
                          <span className="text-xs text-mute">After it finishes</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </Stagger>
            </table>
          </div>
        </>
      )}
    </>
  );
}
