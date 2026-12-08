import Link from "next/link";
import type { Metadata } from "next";
import { buttonClass, Card, EvidenceTag, Notice } from "@/components/ui";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SiteHeader } from "@/components/site/SiteHeader";
import { formatDate, formatInterval, formatPct, scopeLabel } from "@/components/app/format";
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

        <Card className="p-6">
          <div className="flex flex-wrap items-center gap-3">
            <h2 className="font-display text-xl">Reference models</h2>
            <EvidenceTag kind="predicted" />
          </div>
          <dl className="tabnum mt-4 divide-y divide-line text-sm">
            {refs.map((ref) => (
              <div key={ref.alias} className="flex flex-wrap justify-between gap-x-6 gap-y-1 py-2">
                <dt>
                  {ref.label} <span className="font-mono text-xs text-mute">{ref.modelId}</span>
                </dt>
                <dd className="text-mute">
                  Overall {formatPct(ref.overall)}, Frontier {formatPct(ref.frontier)}
                </dd>
              </div>
            ))}
          </dl>
          <p className="mt-4 text-xs text-mute">
            Mean predicted accuracy from the benchmark fits, not measured on these runs.
          </p>
        </Card>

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
            <Notice>No public runs yet. Finish a run and choose Make public on its page.</Notice>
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
                    <tr key={i} className="border-b border-line last:border-0 align-top">
                      <td className="tabnum px-4 py-3 text-mute">{i + 1}</td>
                      <td className="max-w-[280px] px-4 py-3">
                        <span className="wrap-anywhere block font-medium">{run.name}</span>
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
