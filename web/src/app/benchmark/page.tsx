import Image from "next/image";
import Link from "next/link";
import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { Suspense } from "react";
import { BenchExplorer } from "@/components/data/BenchExplorer";
import { MetaBar } from "@/components/data/MetaBar";
import { TaskDetail, type TwinPair } from "@/components/data/TaskDetail";
import type { PublicTask } from "@/components/data/types";
import { Badge, Card, EvidenceTag, Notice, buttonClass } from "@/components/ui";
import { SiteFooter } from "@/components/site/SiteFooter";
import { ScrambleTitle } from "@/components/site/ScrambleTitle";
import { SiteHeader } from "@/components/site/SiteHeader";
import { allTasks } from "@/lib/bench";
import type { BenchTask } from "@/lib/types";
import { getUser } from "@/lib/supabase/server";
import results from "@/data/results.json";
import versions from "@/data/benchmark.versions.json";

export const metadata: Metadata = {
  title: "Benchmark | Pointbreak",
  description: "Benchmark tasks in three versions, v1, v1.1 with matched twins and v1-extra with leak and pressure questions, plus the circuit pilot.",
};

type Row = BenchTask & { questionType: string };
type VersionKey = "v1" | "v1.1" | "v1-extra";
const KEYS: VersionKey[] = ["v1", "v1.1", "v1-extra"];
const pct = (v: number) => `${(v * 100).toFixed(0)}%`;

function countsOf(rows: Row[]) {
  const mains = rows.filter((t) => t.twinOf === null);
  return { mains: mains.length, twins: rows.length - mains.length };
}

function versionData(key: VersionKey): { label: string; rows: Row[]; note: string; items: Array<{ label: string; value: string; title?: string }> } {
  if (key === "v1") {
    const rows = allTasks().map((t) => ({ ...t, questionType: "reach" })) as Row[];
    const c = countsOf(rows);
    const m = results.manifest;
    return {
      label: "v1",
      rows,
      note: "The original benchmark. Each frontier task has a twin that flips one valve.",
      items: [
        { label: "Main tasks", value: `${c.mains} (${c.twins} twins)` },
        { label: "Version (commit)", value: m.git_commit.slice(0, 12), title: m.git_commit },
        { label: "Config hash", value: m.config_sha256.slice(0, 12), title: m.config_sha256 },
        { label: "Evidence date", value: `${results.evidence.date} (${results.evidence.commit})` },
      ],
    };
  }
  const v = versions[key];
  const rows = v.rows as Row[];
  const c = countsOf(rows);
  const checks = v.meta.checks as Record<string, number | boolean>;
  if (key === "v1.1") {
    return {
      label: "v1.1",
      rows,
      note: `Matched twins. Each frontier twin flips one valve and keeps the share of fixtures with water inside ${(v.meta as { twinBand: number[] }).twinBand.map((b) => b.toFixed(1)).join(" to ")}. The detail page shows both shares and the flipped valve.`,
      items: [
        { label: "Main tasks", value: `${c.mains} (${c.twins} twins)` },
        { label: "Twins in band", value: `${checks.twins_in_band ?? "n/a"} of ${c.twins}` },
        { label: "Version (commit)", value: v.meta.gitCommit.slice(0, 12), title: v.meta.gitCommit },
        { label: "Config hash", value: v.meta.configSha256.slice(0, 12), title: v.meta.configSha256 },
      ],
    };
  }
  const qt = v.meta.questionTypes as Record<string, number>;
  return {
    label: "v1-extra",
    rows,
    note: "Two question types on the same pipe networks. Leak asks which smallest set of valves isolates a leak, so its answer is valves. Pressure asks which fixture has the lowest pressure when every pipe is identical and every fixture draws the same flow.",
    items: [
      { label: "Tasks", value: `${rows.length} (${qt.leak} leak, ${qt.pressure} pressure)` },
      { label: "Answers checked", value: `${checks.answers_checked ?? rows.length} of ${rows.length}` },
      { label: "Version (commit)", value: v.meta.gitCommit.slice(0, 12), title: v.meta.gitCommit },
      { label: "Tier basis", value: v.meta.tierBasis.join("; ") || "n/a" },
    ],
  };
}

export default async function BenchmarkPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const signedIn = Boolean(await getUser());
  const { task, version: rawVersion, ...rest } = await searchParams;
  if (typeof rawVersion === "string" && !KEYS.includes(rawVersion as VersionKey)) {
    redirect(rawVersion === "circuit" ? "/benchmark#circuit-title" : "/benchmark");
  }
  const version: VersionKey = KEYS.find((k) => k === rawVersion) ?? "v1";
  const taskId = typeof task === "string" ? task : undefined;
  const data = versionData(version);
  const all = data.rows;
  const keep = new URLSearchParams([
    ...(version === "v1" ? [] : [["version", version] as [string, string]]),
    ...Object.entries(rest).filter((e): e is [string, string] => typeof e[1] === "string"),
  ]);
  const backHref = `/benchmark${keep.size ? `?${keep}` : ""}#explorer`;
  const mains = all.filter((t) => t.twinOf === null);
  const twinParents = new Set(all.filter((t) => t.twinOf).map((t) => t.twinOf));

  const rows: PublicTask[] = mains.map((t) => ({
    id: t.id,
    tier: t.tier,
    questionType: t.questionType,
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
  const pairRow = version === "v1.1" && main ? versions["v1.1"].twinReaches.find((t) => t.task_id === main.id) : undefined;
  const pair: TwinPair | undefined = pairRow
    ? { reachBase: pairRow.reach_base, reachTwin: pairRow.reach_twin, answerChange: pairRow.answer_change }
    : undefined;
  const circuit = results.circuit;
  const circuitModels = Object.entries(circuit.pilot) as Array<[string, (typeof circuit.pilot)[keyof typeof circuit.pilot]]>;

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
              built. Versions differ in their twins and questions. Pick one below.
            </span>
          </p>
        </header>

        <nav aria-label="Benchmark version" className="flex flex-wrap items-center gap-2">
          {KEYS.map((k) => (
            <Link
              key={k}
              href={k === "v1" ? "/benchmark#explorer" : `/benchmark?version=${encodeURIComponent(k)}#explorer`}
              scroll={false}
              aria-current={k === version ? "page" : undefined}
              className={buttonClass(k === version ? "primary" : "secondary")}
            >
              {k === "v1" ? "v1" : k}
            </Link>
          ))}
          <span className="text-sm text-mute">{data.note}</span>
        </nav>

        <MetaBar items={data.items} />

        {taskId ? (
          <section id="detail" tabIndex={-1} aria-labelledby="detail-title" className="space-y-5 outline-none">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <ScrambleTitle id="detail-title" className="font-display text-2xl">Task detail</ScrambleTitle>
              <Link href={backHref} scroll={false} className="text-sm text-mute underline decoration-line-strong underline-offset-4 transition-colors hover:text-ink hover:decoration-ink">
                Back to all tasks
              </Link>
            </div>
            {main ? (
              <TaskDetail main={main} twin={twin} pair={pair} />
            ) : (
              <Notice tone="bad">That task was not found.</Notice>
            )}
          </section>
        ) : null}

        <section id="explorer" tabIndex={-1} aria-labelledby="explorer-title" className="space-y-5 outline-none">
          <ScrambleTitle id="explorer-title" className="font-display text-2xl">Tasks</ScrambleTitle>
          <Suspense fallback={<p className="text-sm text-mute">Loading tasks</p>}>
            <BenchExplorer tasks={rows} />
          </Suspense>
        </section>

        <section aria-labelledby="circuit-title" className="space-y-5 border-t border-line pt-12">
          <div className="flex flex-wrap items-center gap-3">
            <ScrambleTitle id="circuit-title" className="font-display text-2xl">Circuit family</ScrambleTitle>
            <Badge tone="warn">Pilot only</Badge>
          </div>
          <Notice tone="warn">
            {circuit.searched
              ? "A circuit search exists. Its results are not yet on this page."
              : "There is no circuit search, fit or emit. The pilot below is the only circuit run, so there are no circuit results to read."}
          </Notice>
          <div className="grid gap-4 sm:grid-cols-3">
            {circuit.samples.map((s) => (
              <Card key={s.name} className="space-y-3 p-4">
                <Image
                  src={s.image}
                  alt={`Circuit family sample, ${s.name}`}
                  width={1024}
                  height={1024}
                  className="aspect-square w-full rounded-lg bg-white object-contain"
                />
                <p className="text-sm">Sample: {s.name}</p>
              </Card>
            ))}
          </div>
          <Card>
            <div className="flex flex-wrap items-center gap-3">
              <h3 className="font-medium">Pilot, 5 easy and 5 hard tasks per model</h3>
              <EvidenceTag kind="measured" />
            </div>
            <dl className="tabnum mt-4 divide-y divide-line text-sm">
              {circuitModels.map(([alias, p]) => (
                <div key={alias} className="flex flex-wrap justify-between gap-x-6 gap-y-1 py-2">
                  <dt className="font-medium capitalize">{alias}</dt>
                  <dd className="text-mute">
                    Easy {pct(p.easy.accuracy)} ({p.easy.n}), hard {pct(p.hard.accuracy)} ({p.hard.n}), flat across tiers: {p.flat ? "yes" : "no"}
                  </dd>
                </div>
              ))}
            </dl>
            <p className="mt-4 text-xs text-mute">
              Config {circuit.config}. Too small to read on its own, and not a search result.
            </p>
          </Card>
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
