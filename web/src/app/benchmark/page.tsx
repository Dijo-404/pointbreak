import Image from "next/image";
import Link from "next/link";
import { Badge, Card, Notice, PageHeader, cx } from "@/components/ui";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SiteHeader } from "@/components/site/SiteHeader";
import { getUser } from "@/lib/supabase/server";
import bench from "@/data/benchmark.server.json";
import type { BenchTask, Tier } from "@/lib/types";

export const metadata = {
  title: "Benchmark | Pointbreak",
  description: "The 60 main benchmark tasks with their images, tiers, predicted accuracy and stored answers.",
};

const tiers: Array<{ value: "all" | Tier; label: string }> = [
  { value: "all", label: "All" },
  { value: "easy", label: "Easy" },
  { value: "frontier", label: "Frontier" },
  { value: "beyond", label: "Beyond" },
];

const tasks = bench as BenchTask[];
const mainTasks = tasks.filter((t) => t.twinOf === null);
const pct = (v: number) => `${(v * 100).toFixed(0)}%`;

function TaskCard({ task, hasTwin, selected }: { task: BenchTask; hasTwin: boolean; selected: boolean }) {
  return (
    <Card className={cx("flex flex-col gap-3 p-4", selected && "border-accent ring-2 ring-accent/20")}>
      <Image
        src={task.image}
        alt={`Pipe network ${task.id}, ${task.params.n_pipes} pipes, ${task.nFixtures} fixtures`}
        width={1024}
        height={1024}
        loading="lazy"
        className="aspect-square w-full rounded-lg bg-white object-contain"
      />
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone="accent">{task.tier[0].toUpperCase() + task.tier.slice(1)}</Badge>
        {hasTwin ? <Badge tone="warn">Has twin</Badge> : null}
      </div>
      <dl className="tabnum grid grid-cols-2 gap-x-3 gap-y-1 text-xs">
        <dt className="text-mute">Pipes</dt>
        <dd>{task.params.n_pipes}</dd>
        <dt className="text-mute">Crossing rate</dt>
        <dd>{task.params.crossing_rate.toFixed(2)}</dd>
        <dt className="text-mute">Degradation</dt>
        <dd>{task.params.degradation.toFixed(2)}</dd>
        <dt className="text-mute">Valves, fixtures</dt>
        <dd>
          {task.nValves}, {task.nFixtures}
        </dd>
      </dl>
      <dl className="tabnum grid grid-cols-2 gap-2 text-sm">
        <div className="rounded-lg bg-haiku/10 p-2">
          <dt className="text-xs text-mute">Haiku, predicted</dt>
          <dd className="font-medium text-haiku">{pct(task.pHat.haiku)}</dd>
        </div>
        <div className="rounded-lg bg-luna/10 p-2">
          <dt className="text-xs text-mute">Luna, predicted</dt>
          <dd className="font-medium text-luna">{pct(task.pHat.luna)}</dd>
        </div>
      </dl>
      <details className="text-sm">
        <summary className="cursor-pointer text-accent">Show stored answer</summary>
        <p className="tabnum mt-2 font-mono text-xs">{task.answer.length ? task.answer.join(", ") : "NONE"}</p>
      </details>
      <Link href={`/benchmark?tier=${task.tier}&task=${task.id}#detail`} className="text-sm text-accent">
        Open details
      </Link>
    </Card>
  );
}

export default async function BenchmarkPage({
  searchParams,
}: {
  searchParams: Promise<{ tier?: string; task?: string }>;
}) {
  const signedIn = Boolean(await getUser());
  const { tier: tierRaw, task: taskId } = await searchParams;
  const tier = tiers.some((t) => t.value === tierRaw) ? (tierRaw as "all" | Tier) : "all";
  const twinParents = new Set(tasks.filter((t) => t.twinOf).map((t) => t.twinOf));
  const shown = mainTasks.filter((t) => tier === "all" || t.tier === tier);

  const picked = tasks.find((t) => t.id === taskId);
  const main = picked ? (picked.twinOf ? tasks.find((t) => t.id === picked.twinOf) : picked) : undefined;
  const twin = main ? tasks.find((t) => t.twinOf === main.id) : undefined;

  return (
    <>
      <SiteHeader signedIn={signedIn} />
      <main id="main" className="mx-auto max-w-6xl space-y-12 px-4 py-10">
        <PageHeader
          title="Benchmark"
          lead={`${mainTasks.length} main tasks, with the stored answer for each. Predicted accuracy is each reference model's expected accuracy on that task, set when the benchmark was built. Frontier tasks have a twin that flips one valve.`}
        />

        <nav aria-label="Tier filter" className="no-print flex flex-wrap gap-2">
          {tiers.map((t) => (
            <Link
              key={t.value}
              href={t.value === "all" ? "/benchmark" : `/benchmark?tier=${t.value}`}
              aria-current={tier === t.value ? "page" : undefined}
              className={cx(
                "rounded-full border px-3 py-1 text-sm",
                tier === t.value ? "border-ink bg-ink text-paper" : "border-line bg-card text-mute hover:text-ink",
              )}
            >
              {t.label}
            </Link>
          ))}
        </nav>

        <p className="text-sm text-mute">
          Showing {shown.length} task{shown.length === 1 ? "" : "s"}. Predicted accuracy is an estimate, not a measured score.
        </p>

        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {shown.map((t) => (
            <li key={t.id}>
              <TaskCard task={t} hasTwin={twinParents.has(t.id)} selected={t.id === main?.id} />
            </li>
          ))}
        </ul>

        <section id="detail" aria-labelledby="detail-title" className="scroll-mt-6 space-y-5">
          <h2 id="detail-title" className="font-display text-2xl">Task detail</h2>
          {!picked ? (
            <Notice>Pick a task above to see its image, its answer and its twin.</Notice>
          ) : !main ? (
            <Notice tone="bad">That task was not found.</Notice>
          ) : (
            <div className="grid gap-6 md:grid-cols-2">
              <Card className="space-y-3">
                <h3 className="font-medium">Main task {main.id}</h3>
                <Image
                  src={main.image}
                  alt={`Main task ${main.id} pipe network`}
                  width={1024}
                  height={1024}
                  className="aspect-square w-full rounded-lg bg-white object-contain"
                />
                <p className="text-sm">{main.question}</p>
                <p className="text-sm">
                  Stored answer: <span className="font-mono">{main.answer.length ? main.answer.join(", ") : "NONE"}</span>
                </p>
              </Card>
              {twin ? (
                <Card className="space-y-3">
                  <h3 className="font-medium">Twin {twin.id}</h3>
                  <Image
                    src={twin.image}
                    alt={`Twin ${twin.id} of ${main.id}, with valve ${twin.flip} flipped`}
                    width={1024}
                    height={1024}
                    loading="lazy"
                    className="aspect-square w-full rounded-lg bg-white object-contain"
                  />
                  <p className="text-sm">
                    The twin flips valve <span className="font-mono">{twin.flip}</span>. Everything else is the same.
                  </p>
                  <p className="text-sm">
                    Stored answer: <span className="font-mono">{twin.answer.length ? twin.answer.join(", ") : "NONE"}</span>
                  </p>
                </Card>
              ) : (
                <Notice>This task has no twin.</Notice>
              )}
            </div>
          )}
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
