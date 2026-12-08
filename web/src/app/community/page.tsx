import Link from "next/link";
import type { Metadata } from "next";
import { Notice } from "@/components/ui";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SiteHeader } from "@/components/site/SiteHeader";
import { formatDate, formatInterval, formatPct, scopeLabel } from "@/components/app/format";
import { getBoard } from "@/lib/leaderboard";
import { getUser } from "@/lib/supabase/server";

export const metadata: Metadata = {
  title: "Community runs | Pointbreak",
  description: "Benchmark runs that people published. Open any run to see its accuracy by tier and every task.",
};

export default async function CommunityPage() {
  const [signedIn, board] = await Promise.all([getUser().then(Boolean), getBoard("overall")]);
  const runs = [...board].sort((a, b) => (b.finishedAt ?? "").localeCompare(a.finishedAt ?? ""));

  return (
    <>
      <SiteHeader signedIn={signedIn} />
      <main id="main" tabIndex={-1} className="mx-auto w-full min-w-0 max-w-6xl space-y-10 px-4 py-10 outline-none">
        <header className="space-y-4">
          <h1 className="font-display text-4xl tracking-tight sm:text-5xl">Community runs</h1>
          <p className="max-w-2xl text-base leading-relaxed text-mute">
            Runs that their owners published, newest first. Open one to see its accuracy by tier and the answer to every
            task. Model replies, keys and account details stay private.
          </p>
          <p className="text-sm text-mute">
            {signedIn ? (
              <Link href="/app" className="text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink">
                Publish one of your runs
              </Link>
            ) : (
              <Link href="/signup" className="text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink">
                Run your model and publish it
              </Link>
            )}
          </p>
        </header>

        {runs.length === 0 ? (
          <Notice>No published runs yet. Finish a run and choose Publish on its page.</Notice>
        ) : (
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {runs.map((run) => (
              <li key={run.id} className="relative flex flex-col gap-4 rounded-xl border border-line bg-card p-5 hover:border-line-strong">
                <div className="min-w-0 space-y-1">
                  <Link
                    href={`/community/${run.id}`}
                    className="wrap-anywhere font-medium text-ink after:absolute after:inset-0 after:content-[''] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink"
                  >
                    {run.name}
                  </Link>
                  <p className="wrap-anywhere font-mono text-xs text-mute">{run.modelId}</p>
                </div>
                <div>
                  <p className="font-display tabnum text-3xl text-yours">{formatPct(run.overall.p)}</p>
                  <p className="tabnum text-xs text-mute">
                    {run.overall.k} of {run.n} correct, 95% interval {formatInterval(run.overall)}
                  </p>
                </div>
                <dl className="tabnum mt-auto grid grid-cols-3 gap-2 border-t border-line pt-3 text-xs">
                  {(["easy", "frontier", "beyond"] as const).map((tier) => (
                    <div key={tier}>
                      <dt className="text-mute capitalize">{tier}</dt>
                      <dd>{run.tiers[tier].n > 0 ? formatPct(run.tiers[tier].p) : "—"}</dd>
                    </div>
                  ))}
                </dl>
                <p className="text-xs text-mute">
                  {scopeLabel(run.scope)}, {run.finishedAt ? formatDate(run.finishedAt) : "unfinished"}
                </p>
              </li>
            ))}
          </ul>
        )}
      </main>
      <SiteFooter />
    </>
  );
}
