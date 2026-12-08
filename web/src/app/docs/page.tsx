import Image from "next/image";
import Link from "next/link";
import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Contents } from "@/components/data/Contents";
import { citation, meta } from "@/components/data/ledger";
import { ButtonLink, EvidenceTag, Fig } from "@/components/ui";
import { SiteFooter } from "@/components/site/SiteFooter";
import { ScrambleTitle } from "@/components/site/ScrambleTitle";
import { Reveal } from "@/components/site/Reveal";
import { SiteHeader } from "@/components/site/SiteHeader";
import { allTasks } from "@/lib/bench";
import { getUser } from "@/lib/supabase/server";
import results from "@/data/results.json";
import versions from "@/data/benchmark.versions.json";

export const metadata: Metadata = {
  title: "Docs | Pointbreak",
  description: "How Pointbreak builds its tasks, scores answers, labels evidence and runs your model.",
};

const toc = [
  { id: "what", label: "What a pointbreak is" },
  { id: "dials", label: "The three dials" },
  { id: "answers", label: "How answers are computed" },
  { id: "scoring", label: "Scoring" },
  { id: "tiers", label: "Tiers and twins" },
  { id: "evidence", label: "Reading the evidence labels" },
  { id: "cite", label: "How to cite the benchmark" },
  { id: "run", label: "How to run your model" },
  { id: "report", label: "How the report is built" },
  { id: "keys", label: "How API keys are handled" },
  { id: "versions", label: "Benchmark versions" },
  { id: "extra", label: "Leak and pressure questions" },
  { id: "circuit", label: "Circuit family" },
  { id: "envelope", label: "Reliability envelope" },
  { id: "forms", label: "Model forms" },
  { id: "mcp", label: "MCP server" },
  { id: "handcheck", label: "Hand check protocol" },
  { id: "limits", label: "Limitations" },
  { id: "offline", label: "Reproduce offline" },
];

const h2 = "font-display text-2xl tracking-tight";

const v1Tasks = allTasks();
const v1Mains = v1Tasks.filter((t) => t.twinOf === null).length;
const v1Twins = v1Tasks.length - v1Mains;
const v11Meta = versions["v1.1"].meta;
const v11Mains = Object.values(v11Meta.tiers).reduce((a, b) => a + b, 0);
const v11Twins = v11Meta.twins;
const v11Band = v11Meta.twinBand as [number, number];
const extraMeta = versions["v1-extra"].meta;
const extraCount = versions["v1-extra"].rows.length;
const extraLeak = extraMeta.questionTypes.leak;
const extraPressure = extraMeta.questionTypes.pressure;
const pressureNote = results.validators.answerCheck.versions["v1-extra"].independent.note;
const circuitStatus = results.circuit.searched
  ? "a circuit search exists, but its results are not published here."
  : "no search, fit or emit has been run, so there are no circuit results.";

function Section({ id, children }: { id: string; children: ReactNode }) {
  return (
    <section id={id}>
      <Reveal>{children}</Reveal>
    </section>
  );
}
const p = "mt-3 max-w-3xl leading-relaxed xl:max-w-[68ch]";
const list = "mt-3 list-disc space-y-2 pl-5";

export default async function DocsPage() {
  const signedIn = Boolean(await getUser());
  const t = results.tiers;
  const r = results.range;
  const example = allTasks().find((task) => task.twinOf === null && task.tier === "easy");

  return (
    <>
      <SiteHeader signedIn={signedIn} />
      <main id="main" tabIndex={-1} className="mx-auto w-full min-w-0 max-w-6xl px-4 py-10 outline-none">
        <header className="mb-10 space-y-4">
          <h1 className="font-display text-4xl tracking-tight sm:text-5xl">Docs</h1>
          <p className="max-w-2xl text-base leading-relaxed">
            <span className="text-ink">How the benchmark is built, how answers are scored, and how to run your own model.</span>{" "}
            <span className="text-mute">Plain language, short sections.</span>
          </p>
        </header>

        <div className="lg:grid lg:grid-cols-[14rem_1fr] lg:gap-10 print:grid-cols-1">
          <Contents items={toc} label="On this page" />

          <article className="min-w-0 space-y-12 pb-10">
            <Section id="what">
              <ScrambleTitle className={h2}>What a pointbreak is</ScrambleTitle>
              <p className={p}>
                A pointbreak is the difficulty at which a model stops getting a task right half the time. We draw
                pipe-network images, ask which fixtures get water, and raise the difficulty until accuracy falls to 50
                percent.
              </p>
              <p className={p}>
                Every answer key is computed from the pipe graph in code. No model writes or checks a key.
              </p>
              {example ? (
                <figure className="mt-6 max-w-xl">
                  <Image
                    src={example.image}
                    alt="Example benchmark task: a pipe network with water sources, valves, fixtures and overpasses."
                    width={1024}
                    height={1024}
                    priority
                    className="aspect-square w-full rounded-xl border border-line bg-white object-contain"
                  />
                  <figcaption className="mt-3">
                    <Fig>Example main task, Easy tier</Fig>
                  </figcaption>
                </figure>
              ) : null}
            </Section>

            <Section id="dials">
              <ScrambleTitle className={h2}>The three dials</ScrambleTitle>
              <ul className={list}>
                <li>
                  <strong className="font-medium">Pipe count</strong> runs from {r.nPipes[0]} to {r.nPipes[1]} pipes in the network.
                </li>
                <li>
                  <strong className="font-medium">Crossing rate</strong> is how often two pipes cross without a joint, from {r.crossingRate[0]} to{" "}
                  {r.crossingRate[1]}. A crossing can look like a joint, so the picture is ambiguous on purpose.
                </li>
                <li>
                  <strong className="font-medium">Degradation</strong> is how much the image is blurred and noised, from {r.degradation[0]} (clean)
                  to {r.degradation[1]} (full).
                </li>
              </ul>
            </Section>

            <Section id="answers">
              <ScrambleTitle className={h2}>How answers are computed</ScrambleTitle>
              <p className={p}>
                The generator places water sources, valves, fixtures and overpasses. Water spreads along the pipes
                from the source. A valve that is closed blocks flow. The answer is the set of fixtures reached by water.
              </p>
              <p className={p}>
                The model sees the image and the question, then replies with its reasoning and a final line such as{" "}
                <code className="font-mono text-sm">ANSWER: F2, F5</code>.
              </p>
            </Section>

            <Section id="scoring">
              <ScrambleTitle className={h2}>Scoring</ScrambleTitle>
              <p className={p}>
                An answer is correct when its fixture list matches the key exactly. A reply with no readable final line
                is a parse failure, and it counts as wrong. Intervals use the Wilson method for accuracy and a fitted
                logistic curve for pointbreaks.
              </p>
            </Section>

            <Section id="tiers">
              <ScrambleTitle className={h2}>Tiers and twins</ScrambleTitle>
              <p className={p}>
                Tasks are sorted by the reference model&apos;s (Luna) predicted accuracy. Easy tasks have a predicted accuracy of{" "}
                {t.easyMin} or higher. Frontier tasks fall between {t.frontierLow} and {t.frontierHigh}. Beyond tasks are{" "}
                {t.beyondMax} or lower.
              </p>
              <p className={p}>
                Each Frontier task has a twin: the same scene with one valve flipped. Twins test whether a model reads
                the flipped valve.
              </p>
            </Section>

            <Section id="evidence">
              <ScrambleTitle className={h2}>Reading the evidence labels</ScrambleTitle>
              <p className={p}>
                Each number in the results ledger carries one label. The label says how the number was obtained, so you
                can judge how much weight it can bear.
              </p>
              <dl className="mt-6 grid gap-4">
                <div className="grid gap-2 rounded-xl border border-line bg-card p-4 sm:grid-cols-[8rem_1fr] sm:items-start">
                  <dt>
                    <EvidenceTag kind="measured" />
                  </dt>
                  <dd className="text-sm leading-relaxed">
                    Counted or checked directly: accuracy on a set of runs, parse failures, ablation arms, phrasing gaps,
                    Brier scores and validator checks. A measured value is still a sample, so read its interval.
                  </dd>
                </div>
                <div className="grid gap-2 rounded-xl border border-line bg-card p-4 sm:grid-cols-[8rem_1fr] sm:items-start">
                  <dt>
                    <EvidenceTag kind="estimated" />
                  </dt>
                  <dd className="text-sm leading-relaxed">
                    Fitted from the runs with a logistic curve. Pointbreaks and fitted coefficients are estimated. Their
                    intervals overlap, so they are estimates, not measured thresholds.
                  </dd>
                </div>
                <div className="grid gap-2 rounded-xl border border-line bg-card p-4 sm:grid-cols-[8rem_1fr] sm:items-start">
                  <dt>
                    <EvidenceTag kind="predicted" />
                  </dt>
                  <dd className="text-sm leading-relaxed">
                    Set when the benchmark was built: each reference model&apos;s expected accuracy on a task, and the
                    tier thresholds built from it. These are design estimates, not results from your model.
                  </dd>
                </div>
              </dl>
            </Section>

            <Section id="cite">
              <ScrambleTitle className={h2}>How to cite the benchmark</ScrambleTitle>
              <p className={p}>
                Cite the version, the config hash and the seed together with the results. The results file has no
                separate version field, so the git commit is the version. Use these values from{" "}
                <span className="font-mono text-sm">results.json</span>:
              </p>
              <dl className="mt-4 grid gap-x-6 gap-y-2 text-sm sm:grid-cols-[10rem_1fr]">
                <dt className="text-mute">Version (commit)</dt>
                <dd className="break-all font-mono text-xs">{meta.commit}</dd>
                <dt className="text-mute">Config hash</dt>
                <dd className="break-all font-mono text-xs">{meta.configSha256}</dd>
                <dt className="text-mute">Global seed</dt>
                <dd className="tabnum">{meta.seed}</dd>
              </dl>
              <p className="mt-4 text-sm text-mute">Suggested citation:</p>
              <pre className="mt-2 overflow-x-auto whitespace-pre-wrap wrap-break-word rounded-lg border border-line bg-card p-4 font-mono text-xs">
                {citation}
              </pre>
              <div className="mt-4">
                <Link href="/results#ledger" className="text-sm text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink">
                  Go to the results ledger, where the citation can be copied
                </Link>
              </div>
            </Section>

            <Section id="run">
              <ScrambleTitle className={h2}>How to run your model</ScrambleTitle>
              <ol className="mt-3 list-decimal space-y-3 pl-5">
                <li>
                  <strong className="font-medium">Add a key.</strong> Paste an OpenRouter API key on the keys page. It is checked before it is
                  saved.
                </li>
                <li>
                  <strong className="font-medium">Pick a model and a scope.</strong> Choose a model, the quick scope (12 tasks) or the full scope
                  (80 tasks), and a spend cap between $0.10 and $25.
                </li>
                <li>
                  <strong className="font-medium">Start and review.</strong> Watch the run finish live, then review each task with its image,
                  the answer and the reference.
                </li>
              </ol>
            </Section>

            <Section id="report">
              <ScrambleTitle className={h2}>How the report is built</ScrambleTitle>
              <p className={p}>
                The report is made from your run&apos;s stored results only. It lists accuracy with intervals, tier
                results, twin pairs, parse failures, cost and latency. You can download it as Markdown or HTML, and you
                can save it to your account.
              </p>
            </Section>

            <Section id="keys">
              <ScrambleTitle className={h2}>How API keys are handled</ScrambleTitle>
              <ul className={list}>
                <li>Keys are encrypted at rest with AES-256-GCM before they are stored.</li>
                <li>Keys are used only on the server, and only to call the model you pick.</li>
                <li>Keys are never sent to the browser, logged, or included in an error message.</li>
                <li>You can delete a key at any time, and its stored value is removed.</li>
                <li>Each run has a spend cap. When spend reaches the cap, the run pauses.</li>
              </ul>
            </Section>

            <Section id="versions">
              <ScrambleTitle className={h2}>Benchmark versions</ScrambleTitle>
              <p className={p}>
                v1 is the original set: {v1Mains} main tasks and {v1Twins} twins, where each Frontier task has a twin
                that flips one valve. v1.1 has {v11Mains} main tasks and {v11Twins} matched twins. A matched twin flips
                one valve and keeps the share of fixtures with water between {v11Band[0]} and {v11Band[1]}, so the pair
                tests the flipped valve rather than a change in scene size. v1-extra adds {extraCount} questions on the same
                kind of network, described below.
              </p>
              <p className={p}>
                Each version has its own image folder and checks. The benchmark page switches between them and shows both
                shares and the flipped valve for each v1.1 pair.
              </p>
            </Section>

            <Section id="extra">
              <ScrambleTitle className={h2}>Leak and pressure questions</ScrambleTitle>
              <p className={p}>
                Leak asks which smallest set of valves isolates a leak on one pipe. Its answer is a list of valves, not
                fixtures. Pressure asks which fixture has the lowest pressure when every pipe is identical and every
                fixture draws the same flow. Only fixtures that receive water count. Leak has {extraLeak} tasks and pressure has{" "}
                {extraPressure}.
              </p>
              <p className={p}>
                Checking differs by question. The independent solver recomputes leak answers exactly. For pressure, it
                checks only the reachable set, because the lowest-pressure fixture needs a hydraulic solver:{" "}
                {pressureNote}.
              </p>
            </Section>

            <Section id="circuit">
              <ScrambleTitle className={h2}>Circuit family</ScrambleTitle>
              <p className={p}>
                The circuit family uses its own config ({results.circuit.config}) and has its own generator, validator
                and MCP make_task. It is at pilot stage only: {circuitStatus} There is no circuit pointbreak, no envelope
                and no model form for it yet.
              </p>
            </Section>

            <Section id="envelope">
              <ScrambleTitle className={h2}>Reliability envelope</ScrambleTitle>
              <p className={p}>
                The envelope is the pipe count at which a fitted curve falls to 50%, 75% and 90% accuracy, with a 95%
                interval. The 50% point is the research frontier. The 90% point is a policy example, not a guarantee.
                Automate is used only where the envelope rule certifies it. Review covers pipe counts between the
                automate limit and the 50% point, and escalate covers pipe counts above it.
              </p>
              <p className={p}>{results.envelope.escalationNote}</p>
            </Section>

            <Section id="forms">
              <ScrambleTitle className={h2}>Model forms</ScrambleTitle>
              <p className={p}>{results.forms.method}</p>
              <p className={p}>{results.forms.verdict}</p>
            </Section>

            <Section id="mcp">
              <ScrambleTitle className={h2}>MCP server</ScrambleTitle>
              <p className={p}>
                <span className="font-mono text-sm">pointbreak-mcp</span> serves the benchmark to any MCP client over
                stdio. An agent can read the task, make new tasks at chosen dial values and score an answer with the
                same graph-reachability code. Benchmark ids never return their answer when scored.
              </p>
              <ul className={list}>
                <li>
                  <span className="font-mono text-sm">info</span>, <span className="font-mono text-sm">list_tasks</span>,{" "}
                  <span className="font-mono text-sm">get_task</span>: the dials, tiers and task images, never answers.
                </li>
                <li>
                  <span className="font-mono text-sm">make_task</span> and <span className="font-mono text-sm">score</span>:
                  generated tasks come with a handle that scores against the reference.
                </li>
                <li>
                  <span className="font-mono text-sm">results_summary</span>: the published pointbreaks for the main and
                  extra runs, pilot, ablation and Brier scores.
                </li>
                <li>
                  <span className="font-mono text-sm">list_tasks</span>, <span className="font-mono text-sm">get_task</span> and{" "}
                  <span className="font-mono text-sm">score</span> take a benchmark: v1, v1.1 or v1-extra. <span className="font-mono text-sm">make_task</span>{" "}
                  serves the circuit family when <span className="font-mono text-sm">POINTBREAK_CONFIG</span> points at its
                  config; the benchmark tools still serve the pipe-network set.
                </li>
              </ul>
              <pre className="mt-3 overflow-x-auto rounded-lg border border-line bg-card p-4 font-mono text-xs">
                {`uv --directory /path/to/pointbreak run --extra mcp pointbreak-mcp`}
              </pre>
              <p className="mt-3 text-sm text-mute">The full tool reference is in docs/mcp.md in the repository.</p>
            </Section>

            <Section id="handcheck">
              <ScrambleTitle className={h2}>Hand check protocol</ScrambleTitle>
              <p className={p}>
                A person traces ten benchmark images by hand, from the image alone. They list the fixtures that receive
                water, then give a final line such as <code className="font-mono text-sm">ANSWER: F1, F3</code> or{" "}
                <code className="font-mono text-sm">ANSWER: NONE</code>. The answers are compared with the key once the
                trace is finished.
              </p>
              <p className={p}>
                The summary audit asks whether each of 30 task images matches the model-written summary of its failure
                class, in three classes of ten. Results stay in the browser, and both checks download as Markdown in the
                repository format. The{" "}
                <Link href="/handcheck" className="text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink">
                  hand check page
                </Link>{" "}
                runs both. The command <span className="font-mono text-sm">pointbreak handcheck-score</span> scores a sheet
                from the terminal.
              </p>
            </Section>

            <Section id="limits">
              <ScrambleTitle className={h2}>Limitations</ScrambleTitle>
              <ul className={list}>
                <li>Parse failures count as wrong.</li>
                <li>
                  The benchmark has one task family, {results.comparison.rows.length} evaluated models and one reference
                  model for tiering. The circuit family has a pilot only.
                </li>
                <li>Scenes above 48 pipes are not stable against earlier generator versions.</li>
                <li>Some pointbreak intervals overlap, so they are estimates, not measured thresholds.</li>
                <li>Model-written text, such as failure summaries, has not yet been checked by a person.</li>
              </ul>
            </Section>

            <Section id="offline">
              <ScrambleTitle className={h2}>Reproduce offline</ScrambleTitle>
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
            </Section>
          </article>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
