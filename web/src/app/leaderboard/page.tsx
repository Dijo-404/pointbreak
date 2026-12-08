import Link from "next/link";
import type { Metadata } from "next";
import { buttonClass, EvidenceTag, Notice } from "@/components/ui";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SiteHeader } from "@/components/site/SiteHeader";
import { formatDate, formatInterval, formatPct, scopeLabel } from "@/components/app/format";
import { modelColor } from "@/lib/palette";
import { getBoard, getRefs } from "@/lib/leaderboard";
import { getUser } from "@/lib/supabase/server";
import type { Interval } from "@/lib/types";

export const metadata: Metadata = {
  title: "Leaderboard | Pointbreak",
  description: "Runs that people chose to make public, ranked by overall and Frontier-tier accuracy with 95% intervals.",
};

const SORTS = [
  { value: "overall", label: "Overall accuracy" },
  { value: "frontier", label: "Frontier accuracy" },
] as const;

function Acc({ value }: { value: Interval }) {
  if (value.n === 0) return <span className="text-mute">—</span>;
  return (
    <>
      <span className="tabnum">{formatPct(value.p)}</span>
      <span className="tabnum block text-xs text-mute">{formatInterval(value)}</span>
    </>
  );
}

export default async function LeaderboardPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const { sort: raw } = await searchParams;
  const sort = raw === "frontier" ? "frontier" : "overall";
  const [signedIn, board] = await Promise.all([getUser().then(Boolean), getBoard(sort)]);
  const refs = getRefs();

  return (
    <>
      <SiteHeader signedIn={signedIn} />
      <main id="main" tabIndex={-1} className="mx-auto w-full min-w-0 max-w-6xl space-y-10 px-4 py-10 outline-none">
        <header className="space-y-4">
          <h1 className="font-display text-4xl tracking-tight sm:text-5xl">Leaderboard</h1>
          <p className="max-w-2xl text-base leading-relaxed text-mute">
            Finished runs that their owners chose to make public. Accuracy is measured on the main tasks, with a 95%
            Wilson interval. Quick runs cover 12 tasks, so their intervals are wide.
          </p>
        </header>

        <section aria-labelledby="refs-title" className="space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <h2 id="refs-title" className="font-display text-xl">
              Reference models
            </h2>
            <EvidenceTag kind="measured" />
          </div>
          <p className="max-w-3xl text-sm text-mute">
            Published reference runs, measured on the shared holdout of {refs[0]?.holdout.n ?? 0} points. They are kept
            apart from the public runs below, which were chosen by their owners.
          </p>
          <div className="overflow-x-auto rounded-xl border border-line bg-card">
            <table className="tabnum w-full min-w-[40rem] text-left text-sm">
              <caption className="sr-only">Reference models with pointbreak and shared holdout accuracy</caption>
              <thead className="border-b border-line">
                <tr>
                  <th scope="col" className="eyebrow px-4 py-3 font-normal">Reference model</th>
                  <th scope="col" className="eyebrow px-4 py-3 text-right font-normal">Pointbreak, 95% CI</th>
                  <th scope="col" className="eyebrow px-4 py-3 text-right font-normal">Holdout accuracy, 95% CI</th>
                </tr>
              </thead>
              <tbody>
                {refs.map((ref) => (
                  <tr key={ref.alias} className="border-b border-line last:border-0 align-top">
                    <td className="px-4 py-3">
                      <span className="block font-medium" style={{ color: modelColor(ref.alias) }}>{ref.label}</span>
                      <span className="block break-all font-mono text-xs text-mute">{ref.modelId}</span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      {ref.pointbreak.value.toFixed(1)} pipes
                      <span className="block text-xs text-mute">
                        {ref.pointbreak.lo.toFixed(1)} to {ref.pointbreak.hi.toFixed(1)}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      {formatPct(ref.holdout.p)}
                      <span className="block text-xs text-mute">
                        {formatPct(ref.holdout.lo)} to {formatPct(ref.holdout.hi)}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-xs text-mute">
            Full comparison, with forms, envelope and cost, on the <Link href="/results#comparison" className="underline decoration-line-strong underline-offset-4 hover:decoration-ink">results page</Link>.
          </p>
        </section>

        <section aria-labelledby="board-title" className="space-y-4">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <h2 id="board-title" className="font-display text-2xl">
              Public runs
            </h2>
            <nav aria-label="Rank by" className="flex gap-2">
              {SORTS.map((s) => (
                <Link
                  key={s.value}
                  href={`/leaderboard?sort=${s.value}`}
                  aria-current={s.value === sort ? "page" : undefined}
                  className={buttonClass(s.value === sort ? "primary" : "secondary")}
                >
                  {s.label}
                </Link>
              ))}
            </nav>
          </div>

          {board.length === 0 ? (
            <Notice>No public runs yet. Finish a run and choose Publish on its page.</Notice>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-line bg-card">
              <table className="w-full min-w-[860px] text-left text-sm">
                <thead className="border-b border-line">
                  <tr>
                    <th scope="col" className="eyebrow px-4 py-3 font-normal">#</th>
                    <th scope="col" className="eyebrow px-4 py-3 font-normal">Run</th>
                    <th scope="col" className="eyebrow px-4 py-3 text-right font-normal">Tasks</th>
                    <th scope="col" className="eyebrow px-4 py-3 text-right font-normal">Overall</th>
                    <th scope="col" className="eyebrow px-4 py-3 text-right font-normal">Easy</th>
                    <th scope="col" className="eyebrow px-4 py-3 text-right font-normal">Frontier</th>
                    <th scope="col" className="eyebrow px-4 py-3 text-right font-normal">Beyond</th>
                    <th scope="col" className="eyebrow px-4 py-3 font-normal">Finished</th>
                  </tr>
                </thead>
                <tbody>
                  {board.map((run, i) => (
                    <tr key={run.id} className="border-b border-line last:border-0 align-top">
                      <td className="tabnum px-4 py-3 text-mute">{i + 1}</td>
                      <td className="max-w-[280px] px-4 py-3">
                        <Link
                          href={`/community/${run.id}`}
                          className="wrap-anywhere block font-medium text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink"
                        >
                          {run.name}
                        </Link>
                        <span className="wrap-anywhere block font-mono text-xs text-mute">{run.modelId}</span>
                        <span className="block text-xs text-mute">{scopeLabel(run.scope)}</span>
                      </td>
                      <td className="tabnum px-4 py-3 text-right">{run.n}</td>
                      <td className="px-4 py-3 text-right text-yours"><Acc value={run.overall} /></td>
                      <td className="px-4 py-3 text-right"><Acc value={run.tiers.easy} /></td>
                      <td className="px-4 py-3 text-right"><Acc value={run.tiers.frontier} /></td>
                      <td className="px-4 py-3 text-right"><Acc value={run.tiers.beyond} /></td>
                      <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-mute">
                        {run.finishedAt ? formatDate(run.finishedAt) : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
