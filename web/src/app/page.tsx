import { ButtonLink } from "@/components/ui";
import { chartFits } from "@/components/charts/fits";
import { Intro } from "@/components/site/Intro";
import { HowItWorksSection } from "@/components/site/HowItWorksSection";
import { LandingHero } from "@/components/site/LandingHero";
import { ProductPanel } from "@/components/site/ProductPanel";
import { Reveal } from "@/components/site/Reveal";
import { ScrambleTitle } from "@/components/site/ScrambleTitle";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SiteHeader } from "@/components/site/SiteHeader";
import { type MosaicTask, TaskMosaic } from "@/components/site/TaskMosaic";
import { Reel } from "@/components/ui/Reel";
import { getUser } from "@/lib/supabase/server";
import bench from "@/data/benchmark.server.json";
import benchVersions from "@/data/benchmark.versions.json";
import results from "@/data/results.json";

const main = bench.filter((t) => t.twinOf === null);
const twinCount = bench.length - main.length;
const mosaicTasks = main.map(({ id, tier, image, pHat, params }) => ({ id, tier, image, pHat, params })) as MosaicTask[];

const { validators, metrics, range } = results;
const parseFails = metrics.haiku.parse_fail + metrics.luna.parse_fail;
const searchCalls = results.fits.haiku.n + results.calibration.haiku.n + results.fits.luna.n + results.calibration.luna.n;
const blindMax = Math.max(validators.blindBaseline.haiku.accuracy, validators.blindBaseline.luna.accuracy);
const rebuildOk = validators.rebuild.ok ? validators.rebuild.n : 0;
const answerVersions = Object.values(validators.answerCheck.versions);
const answersChecked = answerVersions.reduce((s, b) => s + b.checked, 0);
const answersOk = answerVersions.reduce((s, b) => s + b.checked - b.mismatches.length, 0);

const evidence = [
  { label: "Rebuild hashes", value: `${rebuildOk} of ${validators.rebuild.n}` },
  { label: "Answer check", value: `${answersOk} of ${answersChecked}`, sub: `${answerVersions.length} benchmark versions` },
  { label: "Blind baseline", value: `${Math.round(blindMax * 100)}%`, sub: "blank image scores zero" },
  { label: "Mutations caught", value: `${validators.mutation.killed} of ${validators.mutation.total}` },
  { label: "Parse failures", value: `${parseFails} of ${searchCalls}`, sub: "fit and holdout calls, counted as wrong" },
];

const models = results.comparison.rows;
const fitSizes = [...Object.values(results.envelope.runs.main), ...Object.values(results.envelope.runs.extra)].map((m) => m.nFit);
const versionSizes = [
  `v1 ${main.length} + ${twinCount} twins`,
  ...Object.entries(benchVersions).map(([name, v]) => `${name} ${v.rows.length} tasks`),
];
const facts = [
  { label: "Task family", value: results.circuit.searched ? "Pipe networks, circuit" : "Pipe networks; circuit pilot only" },
  { label: "Models evaluated", value: `${models.length} (${models.map((m) => m.label).join(", ")})` },
  { label: "Shared holdout", value: `${results.sharedHoldout.points} points per model, same for every model` },
  { label: "Calls recorded", value: `${models.reduce((s, m) => s + m.cache.calls, 0)} across all models` },
  { label: "Fit sample", value: `${Math.min(...fitSizes)} to ${Math.max(...fitSizes)} search calls per model` },
  { label: "Benchmark versions", value: versionSizes.join(", ") },
  { label: "Pipe range", value: `${range.nPipes[0]} to ${range.nPipes[1]}` },
];

const features = [
  {
    title: "Run your model",
    text: "Add an OpenRouter key, pick a model and a spend cap, and run the quick or full benchmark.",
  },
  {
    title: "Review every task",
    text: "Open each image with its question, the model's answer and the stored reference, and see why it was right or wrong.",
  },
  {
    title: "Export a research report",
    text: "Download a Markdown or HTML report built from your run's results, with intervals and the limits stated.",
  },
];

export default async function Home() {
  const signedIn = Boolean(await getUser());
  const fits = chartFits();

  return (
    <>
      <Intro />
      <SiteHeader signedIn={signedIn} />
      <main id="main" tabIndex={-1} className="outline-none mx-auto w-full min-w-0 max-w-6xl space-y-24 px-4 pb-8">
        <LandingHero fits={fits} signedIn={signedIn} />

        <section aria-label="Evidence" className="grid grid-cols-2 divide-x divide-y divide-line border-y border-line md:grid-cols-5 md:divide-y-0">
          {evidence.map((e) => (
            <div key={e.label} className="space-y-1.5 px-4 py-5">
              <p className="text-sm text-mute">{e.label}</p>
              <p className="font-display tabnum text-3xl">
                <Reel value={e.value} />
              </p>
              {e.sub ? <p className="text-xs text-faint">{e.sub}</p> : null}
            </div>
          ))}
        </section>

        <section aria-label="Statement" className="grid gap-10 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)] lg:gap-16">
          <p className="font-display text-2xl leading-snug sm:text-4xl">
            <span className="text-ink">Answers come from graph reachability in code, not from a model.</span>{" "}
            <span className="text-mute">
              Difficulty is searched, not hand-tuned: each image has its dials turned until a model&apos;s accuracy
              crosses 50 percent, so the breaking point is found rather than picked.
            </span>
          </p>
          <Reveal as="dl" each className="divide-y divide-line self-start border-y border-line text-sm">
            {facts.map((f) => (
              <div key={f.label} className="flex items-baseline justify-between gap-6 py-3">
                <dt className="text-mute">{f.label}</dt>
                <dd className="tabnum text-right">{f.value}</dd>
              </div>
            ))}
          </Reveal>
        </section>

        <HowItWorksSection />

        <section aria-labelledby="mosaic" className="space-y-8">
          <ScrambleTitle id="mosaic" className="font-display max-w-2xl text-3xl sm:text-4xl">
            Every main task, easy to beyond.
          </ScrambleTitle>
          <TaskMosaic tasks={mosaicTasks} />
        </section>

        <section aria-labelledby="product" className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)] lg:items-start">
          <Reveal className="space-y-8">
            <ScrambleTitle id="product" className="font-display text-3xl sm:text-4xl">
              A result you can check, task by task.
            </ScrambleTitle>
            <ul className="divide-y divide-line border-y border-line">
              {features.map((f) => (
                <li key={f.title} className="space-y-1.5 py-5">
                  <h3 className="text-base font-medium">{f.title}</h3>
                  <p className="text-sm leading-relaxed text-mute">{f.text}</p>
                </li>
              ))}
            </ul>
            <div className="flex flex-wrap gap-3">
              <ButtonLink href={signedIn ? "/app/runs/new" : "/signup"} className="h-10">Run your model</ButtonLink>
              <ButtonLink href="/results" variant="secondary" className="h-10">
                See the results
              </ButtonLink>
            </div>
          </Reveal>
          <ProductPanel />
        </section>

        <section aria-label="Get started" className="border-t border-line pt-16">
          <Reveal each className="flex flex-col items-start gap-6 sm:flex-row sm:items-end sm:justify-between">
            <div className="max-w-xl space-y-3">
              <ScrambleTitle as="h2" className="font-display text-3xl sm:text-4xl">
                Run your model on the benchmark.
              </ScrambleTitle>
              <p className="text-sm leading-relaxed text-mute">
                Your key stays encrypted on the server. Set a spend cap and stop at any point. Results show intervals and
                the limits, not just a score.
              </p>
            </div>
            <div className="flex shrink-0 flex-wrap gap-3">
              <ButtonLink href={signedIn ? "/app/runs/new" : "/signup"} className="h-10">Run your model</ButtonLink>
              <ButtonLink href="/docs" variant="secondary" className="h-10">
                Read the docs
              </ButtonLink>
            </div>
          </Reveal>
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
