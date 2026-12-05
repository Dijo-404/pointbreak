import Link from "next/link";
import { Suspense } from "react";
import { BenchExplorer } from "@/components/data/BenchExplorer";
import { MetaBar } from "@/components/data/MetaBar";
import { TaskDetail } from "@/components/data/TaskDetail";
import type { PublicTask } from "@/components/data/types";
import { Notice } from "@/components/ui";
import { SiteFooter } from "@/components/site/SiteFooter";
import { ScrambleTitle } from "@/components/site/ScrambleTitle";
import { SiteHeader } from "@/components/site/SiteHeader";
import { allTasks } from "@/lib/bench";
import { getUser } from "@/lib/supabase/server";
import results from "@/data/results.json";

export const metadata = {
  title: "Benchmark | Pointbreak",
  description: "The 60 main benchmark tasks with their images, tiers, predicted accuracy and stored answers.",
};

export default async function BenchmarkPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const signedIn = Boolean(await getUser());
  const { task, ...rest } = await searchParams;
  const taskId = typeof task === "string" ? task : undefined;
  const keep = new URLSearchParams(Object.entries(rest).filter((e): e is [string, string] => typeof e[1] === "string"));
  const backHref = `/benchmark${keep.size ? `?${keep}` : ""}#explorer`;
  const all = allTasks();
  const mains = all.filter((t) => t.twinOf === null);
  const twinParents = new Set(all.filter((t) => t.twinOf).map((t) => t.twinOf));

  const rows: PublicTask[] = mains.map((t) => ({
    id: t.id,
    tier: t.tier,
    hasTwin: twinParents.has(t.id),
    pipes: t.params.n_pipes,
    crossing: t.params.crossing_rate,
    degradation: t.params.degradation,
    valves: t.nValves,
    fixtures: t.nFixtures,
    overpasses: t.nOverpasses,
    haiku: t.pHat.haiku,
    luna: t.pHat.luna,
    image: t.image,
  }));

  const picked = all.find((t) => t.id === taskId);
  const main = picked ? (picked.twinOf ? all.find((t) => t.id === picked.twinOf) : picked) : undefined;
  const twin = main ? all.find((t) => t.twinOf === main.id) : undefined;
  const m = results.manifest;

  return (
    <>
      <SiteHeader signedIn={signedIn} />
      <main id="main" tabIndex={-1} className="mx-auto w-full min-w-0 max-w-6xl space-y-12 px-4 py-10 outline-none">
        <header className="space-y-4">
          <h1 className="font-display text-4xl tracking-tight sm:text-5xl">Benchmark</h1>
          <p className="max-w-2xl text-base leading-relaxed">
            <span className="text-ink">Each task is a pipe-network image with a stored answer.</span>{" "}
            <span className="text-mute">
              Predicted accuracy is each reference model&apos;s expected accuracy on that task, set when the benchmark was
              built. Frontier tasks have a twin that flips one valve.
            </span>
          </p>
        </header>

        <MetaBar
          items={[
            { label: "Main tasks", value: `${mains.length} (${all.length - mains.length} twins)` },
            { label: "Version (commit)", value: m.git_commit.slice(0, 12), title: m.git_commit },
            { label: "Config hash", value: m.config_sha256.slice(0, 12), title: m.config_sha256 },
            { label: "Evidence date", value: `${results.evidence.date} (${results.evidence.commit})` },
          ]}
        />

        {taskId ? (
          <section id="detail" tabIndex={-1} aria-labelledby="detail-title" className="space-y-5 outline-none">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <ScrambleTitle id="detail-title" className="font-display text-2xl">Task detail</ScrambleTitle>
              <Link href={backHref} scroll={false} className="text-sm text-mute underline decoration-line-strong underline-offset-4 transition-colors hover:text-ink hover:decoration-ink">
                Back to all tasks
              </Link>
            </div>
            {main ? <TaskDetail main={main} twin={twin} /> : <Notice tone="bad">That task was not found.</Notice>}
          </section>
        ) : null}

        <section id="explorer" tabIndex={-1} aria-labelledby="explorer-title" className="space-y-5 outline-none">
          <ScrambleTitle id="explorer-title" className="font-display text-2xl">Tasks</ScrambleTitle>
          <Suspense fallback={<p className="text-sm text-mute">Loading tasks</p>}>
            <BenchExplorer tasks={rows} />
          </Suspense>
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
