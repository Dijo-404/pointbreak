import { ButtonLink, Fig } from "@/components/ui";
import { chartFits } from "@/components/charts/fits";
import { HowItWorks } from "@/components/site/HowItWorks";
import { LandingHero } from "@/components/site/LandingHero";
import { ProductPanel } from "@/components/site/ProductPanel";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SiteHeader } from "@/components/site/SiteHeader";
import { type MosaicTask, TaskMosaic } from "@/components/site/TaskMosaic";
import { getUser } from "@/lib/supabase/server";
import bench from "@/data/benchmark.server.json";
import results from "@/data/results.json";

const main = bench.filter((t) => t.twinOf === null);
const twinCount = bench.length - main.length;
const mosaicTasks = main.map(({ id, tier, image, pHat, params }) => ({ id, tier, image, pHat, params })) as MosaicTask[];

const { validators, metrics, range } = results;
const parseFails = metrics.haiku.parse_fail + metrics.luna.parse_fail;
const searchCalls = results.fits.haiku.n + results.calibration.haiku.n + results.fits.luna.n + results.calibration.luna.n;
const blindMax = Math.max(validators.blindBaseline.haiku.accuracy, validators.blindBaseline.luna.accuracy);
const rebuildOk = validators.rebuild.ok ? validators.rebuild.n : 0;
const answersOk = validators.answerCheck.checked - validators.answerCheck.mismatches.length;

const evidence = [
  { label: "Rebuild hashes", value: `${rebuildOk} of ${validators.rebuild.n}` },
  { label: "Answer check", value: `${answersOk} of ${validators.answerCheck.checked}` },
  { label: "Blind baseline", value: `${Math.round(blindMax * 100)}%`, sub: "blank image scores zero" },
  { label: "Mutations caught", value: `${validators.mutation.killed} of ${validators.mutation.total}` },
  { label: "Parse failures", value: `${parseFails} of ${searchCalls}`, sub: "search calls, counted as wrong" },
];

const facts = [
  { label: "Task family", value: "Pipe networks" },
  { label: "Models evaluated", value: `${Object.keys(results.fits).length} (Haiku, Luna)` },
  { label: "Calls recorded per model", value: `${metrics.haiku.calls}` },
  { label: "Fit sample", value: `${results.fits.haiku.n} per model` },
  { label: "Benchmark size", value: `${main.length} tasks + ${twinCount} twins` },
  { label: "Reference models", value: "Haiku, Luna" },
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
      <SiteHeader signedIn={signedIn} />
      <main id="main" className="mx-auto w-full min-w-0 max-w-6xl space-y-24 px-4 pb-8">
        <LandingHero fits={fits} facts={facts} signedIn={signedIn} />

        <section aria-label="Evidence" className="grid grid-cols-2 divide-x divide-y divide-line border-y border-line md:grid-cols-5 md:divide-y-0">
          {evidence.map((e) => (
            <div key={e.label} className="space-y-1.5 px-4 py-5">
              <p className="eyebrow">{e.label}</p>
              <p className="font-display tabnum text-3xl">{e.value}</p>
              {e.sub ? <p className="text-xs text-mute">{e.sub}</p> : null}
            </div>
          ))}
        </section>

        <section aria-label="Statement" className="space-y-4">
          <p className="font-display max-w-3xl text-2xl leading-snug sm:text-4xl">
            <span className="text-ink">Answers come from graph reachability in code, not from a model.</span>{" "}
            <span className="text-mute">
              Difficulty is searched, not hand-tuned: each image has its dials turned until a model&apos;s accuracy
              crosses 50 percent, so the breaking point is found rather than picked.
            </span>
          </p>
        </section>

        <HowItWorks />

        <section aria-labelledby="mosaic" className="space-y-8">
          <div className="max-w-2xl space-y-3">
            <p className="eyebrow">Task mosaic</p>
            <h2 id="mosaic" className="font-display text-3xl tracking-tight sm:text-4xl">
              Every main task, easy to beyond.
            </h2>
          </div>
          <TaskMosaic tasks={mosaicTasks} />
        </section>

        <section aria-labelledby="product" className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)] lg:items-start">
          <div className="space-y-8">
            <div className="space-y-3">
              <p className="eyebrow">In the app</p>
              <h2 id="product" className="font-display text-3xl tracking-tight sm:text-4xl">
                A result you can check, task by task.
              </h2>
            </div>
            <ol className="divide-y divide-line border-y border-line">
              {features.map((f, i) => (
                <li key={f.title} className="grid gap-2 py-5 sm:grid-cols-[3rem_1fr]">
                  <span className="eyebrow pt-1">0{i + 1}</span>
                  <div className="space-y-1.5">
                    <h3 className="font-display text-xl">{f.title}</h3>
                    <p className="text-sm text-mute">{f.text}</p>
                  </div>
                </li>
              ))}
            </ol>
            <div className="flex flex-wrap gap-3">
              <ButtonLink href={signedIn ? "/app/runs/new" : "/signup"}>Run your model</ButtonLink>
              <ButtonLink href="/results" variant="secondary">
                See the results
              </ButtonLink>
            </div>
          </div>
          <ProductPanel />
        </section>

        <section aria-label="Get started">
          <div className="frame flex flex-col items-start gap-6 rounded-sm p-8 sm:flex-row sm:items-center sm:justify-between sm:p-10">
            <div className="max-w-xl space-y-3">
              <Fig n="4.1">Start a run</Fig>
              <h2 className="font-display text-3xl tracking-tight sm:text-4xl">Run your model on the benchmark.</h2>
              <p className="text-sm text-mute">
                Your key stays encrypted on the server. Set a spend cap and stop at any point. Results show intervals
                and the limits, not just a score.
              </p>
            </div>
            <div className="flex shrink-0 flex-wrap gap-3">
              <ButtonLink href={signedIn ? "/app/runs/new" : "/signup"}>Run your model</ButtonLink>
              <ButtonLink href="/docs" variant="secondary">
                Read the docs
              </ButtonLink>
            </div>
          </div>
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
