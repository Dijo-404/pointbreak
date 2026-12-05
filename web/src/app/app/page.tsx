import Link from "next/link";
import { ButtonLink, Card, PageHeader, Stat } from "@/components/ui";
import { RunStatusBadge } from "@/components/app/StatusBadge";
import { formatDate, formatPct, formatUsd, scopeLabel } from "@/components/app/format";
import { getReviewRows, listRuns } from "@/lib/runs";
import { summarizeRun } from "@/lib/summary";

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
        lead="Each run asks one model the same pipe-network questions and scores its answers."
        actions={<ButtonLink href="/app/runs/new">New run</ButtonLink>}
      />

      <div className="mb-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Runs" value={runs.length} />
        <Stat label="Finished" value={finished.length} />
        <Stat label="Spent" value={formatUsd(spent)} />
        <Stat label="Best finished run" value={formatPct(best)} sub="Overall accuracy" />
      </div>

      {runs.length === 0 ? (
        <Card className="p-8">
          <h2 className="font-display text-2xl">Three steps to your first report</h2>
          <ol className="mt-6 grid gap-6 sm:grid-cols-3">
            <li>
              <p className="font-medium">1. Add a key</p>
              <p className="mt-1 text-sm text-mute">
                Add an OpenRouter key on the{" "}
                <Link href="/app/keys" className="text-accent underline underline-offset-2">
                  Keys page
                </Link>
                .
              </p>
            </li>
            <li>
              <p className="font-medium">2. Start a run</p>
              <p className="mt-1 text-sm text-mute">
                Pick a model and a scope. Quick takes a few minutes. Full covers all 80 tasks.
              </p>
            </li>
            <li>
              <p className="font-medium">3. Read the report</p>
              <p className="mt-1 text-sm text-mute">
                Results show accuracy by tier, twin consistency and every answer you can review.
              </p>
            </li>
          </ol>
        </Card>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-line bg-card">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead className="border-b border-line text-xs uppercase tracking-wide text-mute">
              <tr>
                <th scope="col" className="px-4 py-3 font-medium">Name</th>
                <th scope="col" className="px-4 py-3 font-medium">Model</th>
                <th scope="col" className="px-4 py-3 font-medium">Scope</th>
                <th scope="col" className="px-4 py-3 font-medium">Status</th>
                <th scope="col" className="px-4 py-3 text-right font-medium">Accuracy</th>
                <th scope="col" className="px-4 py-3 text-right font-medium">Spent</th>
                <th scope="col" className="px-4 py-3 font-medium">Date</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((run) => (
                <tr key={run.id} className="border-b border-line last:border-0">
                  <td className="px-4 py-3">
                    <Link href={`/app/runs/${run.id}`} className="font-medium text-accent underline underline-offset-2">
                      {run.name}
                    </Link>
                  </td>
                  <td className="px-4 py-3 font-mono text-xs">{run.model_id}</td>
                  <td className="px-4 py-3">{scopeLabel(run.scope)}</td>
                  <td className="px-4 py-3">
                    <RunStatusBadge status={run.status} />
                  </td>
                  <td className="tabnum px-4 py-3 text-right">
                    {run.status === "done" ? formatPct(accuracy.get(run.id)) : "—"}
                  </td>
                  <td className="tabnum px-4 py-3 text-right">{formatUsd(run.spent_usd)}</td>
                  <td className="px-4 py-3 text-mute">{formatDate(run.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
