import type { Metadata } from "next";
import { ButtonLink, PageHeader } from "@/components/ui";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SiteHeader } from "@/components/site/SiteHeader";
import { getUser } from "@/lib/supabase/server";
import results from "@/data/results.json";

export const metadata: Metadata = {
  title: "Docs | Pointbreak",
  description: "How Pointbreak builds its tasks, scores answers and runs your model.",
};

const toc = [
  ["what", "What a pointbreak is"],
  ["dials", "The three dials"],
  ["answers", "How answers are computed"],
  ["scoring", "Scoring"],
  ["tiers", "Tiers and twins"],
  ["run", "How to run your model"],
  ["report", "How the report is built"],
  ["keys", "How API keys are handled"],
  ["limits", "Limitations"],
  ["offline", "Reproduce offline"],
] as const;

const h2 = "font-display text-2xl scroll-mt-6";
const p = "mt-3 max-w-3xl leading-relaxed";

export default async function DocsPage() {
  const signedIn = Boolean(await getUser());
  const t = results.tiers;
  const r = results.range;

  return (
    <>
      <SiteHeader signedIn={signedIn} />
      <main id="main" className="mx-auto max-w-6xl px-4 py-10">
        <PageHeader
          title="Docs"
          lead="How the benchmark is built, how answers are scored, and how to run your own model. Plain language, short sections."
        />

        <div className="lg:grid lg:grid-cols-[14rem_1fr] lg:gap-10">
          <nav aria-label="On this page" className="no-print mb-8 lg:sticky lg:top-6 lg:mb-0 lg:self-start">
            <ol className="flex flex-wrap gap-x-4 gap-y-1 text-sm lg:flex-col">
              {toc.map(([id, label]) => (
                <li key={id}>
                  <a href={`#${id}`} className="text-mute hover:text-ink">
                    {label}
                  </a>
                </li>
              ))}
            </ol>
          </nav>

          <article className="min-w-0 space-y-12 pb-10">
            <section id="what">
              <h2 className={h2}>What a pointbreak is</h2>
              <p className={p}>
                A pointbreak is the difficulty at which a model stops getting a task right half the time. We draw
                pipe-network images, ask which fixtures get water, and raise the difficulty until accuracy falls to 50
                percent.
              </p>
              <p className={p}>
                Every answer key is computed from the pipe graph in code. No model writes or checks a key.
              </p>
            </section>

            <section id="dials">
              <h2 className={h2}>The three dials</h2>
              <ul className="mt-3 list-disc space-y-2 pl-5">
                <li>
                  <strong>Pipe count</strong> runs from {r.nPipes[0]} to {r.nPipes[1]} pipes in the network.
                </li>
                <li>
                  <strong>Crossing rate</strong> is how often two pipes cross without a joint, from {r.crossingRate[0]} to{" "}
                  {r.crossingRate[1]}. A crossing can look like a joint, so the picture is ambiguous on purpose.
                </li>
                <li>
                  <strong>Degradation</strong> is how much the image is blurred and noised, from {r.degradation[0]} (clean)
                  to {r.degradation[1]} (full).
                </li>
              </ul>
            </section>

            <section id="answers">
              <h2 className={h2}>How answers are computed</h2>
              <p className={p}>
                The generator places water sources, valves, fixtures and overpasses. Water spreads along the pipes
                from the source. A valve that is closed blocks flow. The answer is the set of fixtures reached by water.
              </p>
              <p className={p}>
                The model sees the image and the question, then replies with its reasoning and a final line such as
                <code className="mx-1 font-mono text-sm">ANSWER: F2, F5</code>.
              </p>
            </section>

            <section id="scoring">
              <h2 className={h2}>Scoring</h2>
              <p className={p}>
                An answer is correct when its fixture list matches the key exactly. A reply with no readable final line
                is a parse failure, and it counts as wrong. Intervals use the Wilson method for accuracy and a fitted
                logistic curve for pointbreaks.
              </p>
            </section>

            <section id="tiers">
              <h2 className={h2}>Tiers and twins</h2>
              <p className={p}>
                Tasks are sorted by the reference models&apos; predicted accuracy. Easy tasks have a predicted accuracy of{" "}
                {t.easyMin} or higher. Frontier tasks fall between {t.frontierLow} and {t.frontierHigh}. Beyond tasks are{" "}
                {t.beyondMax} or lower.
              </p>
              <p className={p}>
                Each Frontier task has a twin: the same scene with one valve flipped. Twins test whether a model reads
                the flipped valve.
              </p>
            </section>

            <section id="run">
              <h2 className={h2}>How to run your model</h2>
              <ol className="mt-3 list-decimal space-y-3 pl-5">
                <li>
                  <strong>Add a key.</strong> Paste an OpenRouter API key on the keys page. It is checked before it is
                  saved.
                </li>
                <li>
                  <strong>Pick a model and a scope.</strong> Choose a model, the quick scope (12 tasks) or the full scope
                  (80 tasks), and a spend cap between $0.10 and $25.
                </li>
                <li>
                  <strong>Start and review.</strong> Watch the run finish live, then review each task with its image,
                  the answer and the reference.
                </li>
              </ol>
            </section>

            <section id="report">
              <h2 className={h2}>How the report is built</h2>
              <p className={p}>
                The report is made from your run&apos;s stored results only. It lists accuracy with intervals, tier
                results, twin pairs, parse failures, cost and latency. You can download it as Markdown or HTML, and you
                can save it to your account.
              </p>
            </section>

            <section id="keys">
              <h2 className={h2}>How API keys are handled</h2>
              <ul className="mt-3 list-disc space-y-2 pl-5">
                <li>Keys are encrypted at rest with AES-256-GCM before they are stored.</li>
                <li>Keys are used only on the server, and only to call the model you pick.</li>
                <li>Keys are never sent to the browser, logged, or included in an error message.</li>
                <li>You can delete a key at any time, and its stored value is removed.</li>
                <li>Each run has a spend cap. When spend reaches the cap, the run pauses.</li>
              </ul>
            </section>

            <section id="limits">
              <h2 className={h2}>Limitations</h2>
              <ul className="mt-3 list-disc space-y-2 pl-5">
                <li>Parse failures count as wrong.</li>
                <li>The benchmark has one task family and two reference models.</li>
                <li>Scenes above 48 pipes are not stable against earlier generator versions.</li>
                <li>The intervals on the pointbreaks overlap, so they are estimates, not measured thresholds.</li>
                <li>Model-written text, such as failure summaries, has not yet been checked by a person.</li>
              </ul>
            </section>

            <section id="offline">
              <h2 className={h2}>Reproduce offline</h2>
              <p className={p}>
                Reproduce the offline run in a container with no network access. Build the image, then run it with
                networking turned off:
              </p>
              <pre className="mt-3 overflow-x-auto rounded-lg border border-line bg-card p-4 font-mono text-sm">
                {`docker build -t pointbreak .
docker run --rm --network none pointbreak`}
              </pre>
              <div className="mt-5">
                <ButtonLink href="/results" variant="secondary">
                  See the results
                </ButtonLink>
              </div>
            </section>
          </article>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
