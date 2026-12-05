import Link from "next/link";
import type { Metadata } from "next";
import { ChartDownload } from "@/components/data/ChartDownload";
import { Contents } from "@/components/data/Contents";
import { IntervalPlot, type PlotRow } from "@/components/data/IntervalPlot";
import { LedgerExport } from "@/components/data/LedgerExport";
import { LedgerTable } from "@/components/data/LedgerTable";
import { MetaBar } from "@/components/data/MetaBar";
import { ReliabilityPlot } from "@/components/data/ReliabilityPlot";
import { ScrollBox } from "@/components/data/ScrollBox";
import { citation, ledger, meta } from "@/components/data/ledger";
import { PointbreakPanel } from "@/components/charts/PointbreakPanel";
import { chartFits } from "@/components/charts/fits";
import { Badge, Card, EvidenceTag, Fig, Notice, Stat } from "@/components/ui";
import { Reel } from "@/components/ui/Reel";
import { SiteFooter } from "@/components/site/SiteFooter";
import { ScrambleTitle } from "@/components/site/ScrambleTitle";
import { SiteHeader } from "@/components/site/SiteHeader";
import { getUser } from "@/lib/supabase/server";
import results from "@/data/results.json";

export const metadata: Metadata = {
  title: "Results | Pointbreak",
  description: "Pointbreaks, fitted coefficients, ablation, failure attribution, validators and limits for the Pointbreak benchmark.",
};

const COLOR = { haiku: "var(--haiku)", luna: "var(--luna)", codex: "var(--mute)" } as const;

const sections = [
  { id: "ledger", label: "Results ledger" },
  { id: "headline", label: "Headline pointbreaks" },
  { id: "coefficients", label: "Fitted coefficients" },
  { id: "pilot", label: "Pilot" },
  { id: "ablation", label: "Ablation" },
  { id: "attribution", label: "Failure attribution" },
  { id: "phrasing", label: "Phrasing test" },
  { id: "validators", label: "Validators" },
  { id: "calibration", label: "Calibration" },
  { id: "provenance", label: "Provenance" },
  { id: "limitations", label: "Limitations" },
];

const pct = (v: number) => `${(v * 100).toFixed(0)}%`;
const range = (lo: number, hi: number, digits = 2) => `${lo.toFixed(digits)} to ${hi.toFixed(digits)}`;
const pctRange = (lo: number, hi: number) => `${pct(lo)} to ${pct(hi)}`;

const coefNames = ["Intercept", "Pipe count (full 8 to 80 range)", "Crossing rate (0 to 0.6 scale)", "Degradation (0 to 1)"];
const coefRows = (key: "haiku" | "luna"): PlotRow[] =>
  results.fits[key].coef.map((v, i) => ({
    label: coefNames[i],
    value: v,
    lo: results.fits[key].ci95[i][0],
    hi: results.fits[key].ci95[i][1],
    color: COLOR[key],
    text: `${v.toFixed(2)}, 95% ${range(results.fits[key].ci95[i][0], results.fits[key].ci95[i][1])}`,
  }));
const coefTicks = [-8, -6, -4, -2, 0, 2, 4, 6].map((v) => ({ value: v, label: String(v) }));

const ab = results.ablation;
const ablationRows: PlotRow[] = [
  {
    label: "Haiku, image",
    value: ab.vision.haiku.accuracy,
    lo: ab.vision.haiku.wilson[0],
    hi: ab.vision.haiku.wilson[1],
    color: COLOR.haiku,
    text: `${pct(ab.vision.haiku.accuracy)} of ${ab.vision.haiku.n}, 95% ${pctRange(ab.vision.haiku.wilson[0], ab.vision.haiku.wilson[1])}`,
  },
  {
    label: "Luna, image",
    value: ab.vision.luna.accuracy,
    lo: ab.vision.luna.wilson[0],
    hi: ab.vision.luna.wilson[1],
    color: COLOR.luna,
    text: `${pct(ab.vision.luna.accuracy)} of ${ab.vision.luna.n}, 95% ${pctRange(ab.vision.luna.wilson[0], ab.vision.luna.wilson[1])}`,
  },
  {
    label: "Haiku, text",
    value: ab.text.haiku.accuracy,
    lo: ab.text.haiku.wilson[0],
    hi: ab.text.haiku.wilson[1],
    color: COLOR.haiku,
    text: `${pct(ab.text.haiku.accuracy)} of ${ab.text.haiku.n}, 95% ${pctRange(ab.text.haiku.wilson[0], ab.text.haiku.wilson[1])}`,
  },
  {
    label: "Luna, text",
    value: ab.text.luna.accuracy,
    lo: ab.text.luna.wilson[0],
    hi: ab.text.luna.wilson[1],
    color: COLOR.luna,
    text: `${pct(ab.text.luna.accuracy)} of ${ab.text.luna.n}, 95% ${pctRange(ab.text.luna.wilson[0], ab.text.luna.wilson[1])}`,
  },
  {
    label: "Codex, code (one model, not compared)",
    value: ab.code.codex.accuracy,
    lo: ab.code.codex.wilson[0],
    hi: ab.code.codex.wilson[1],
    color: COLOR.codex,
    text: `${pct(ab.code.codex.accuracy)} of ${ab.code.codex.n}, 95% ${pctRange(ab.code.codex.wilson[0], ab.code.codex.wilson[1])}`,
  },
];
const pctTicks = [0, 0.25, 0.5, 0.75, 1].map((v) => ({ value: v, label: pct(v) }));

const attr = results.attribution;
const summaries = results.attributionSummaries as Record<string, { summary: string; examples: string[] }>;
const classNames: Record<string, string> = {
  label_error: "Label error",
  other: "Other",
  valve_misread: "Valve misread",
  valve_ignored: "Valve ignored",
  crossing_as_joint: "Crossing read as joint",
};

function ClassCounts({ model, data }: { model: string; data: Record<string, number> }) {
  return (
    <div className="rounded-lg border border-line p-4">
      <h4 className="font-medium">{model}</h4>
      <ul className="tabnum mt-2 space-y-1 text-sm">
        {Object.entries(data).map(([k, v]) => (
          <li key={k} className="flex justify-between gap-4">
            <span className="text-mute">{classNames[k] ?? k}</span>
            <span>{v}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default async function ResultsPage() {
  const signedIn = Boolean(await getUser());
  const fits = chartFits();
  const v = results.validators;
  const models = results.models;
  const m = results.metrics;

  const evidenceCells = [
    { label: "Answer check", value: v.answerCheck.ok ? "Pass" : "Fail", sub: `${v.answerCheck.checked} answers, ${v.answerCheck.mismatches.length} mismatches` },
    { label: "Rebuild hashes", value: v.rebuild.ok ? "Pass" : "Fail", sub: `${v.rebuild.n} scenes rebuilt from seeds` },
    { label: "Mutation test", value: `${v.mutation.killed} of ${v.mutation.total}`, sub: "Deliberate bugs caught" },
    {
      label: "Blind baseline",
      value: `${pct(v.blindBaseline.haiku.accuracy)} / ${pct(v.blindBaseline.luna.accuracy)}`,
      sub: `Answers without the image, n=${v.blindBaseline.haiku.n} each`,
    },
  ];

  return (
    <>
      <SiteHeader signedIn={signedIn} />
      <main id="main" className="mx-auto w-full min-w-0 max-w-6xl space-y-10 px-4 py-10">
        <header className="space-y-4">
          <h1 className="font-display text-4xl tracking-tight sm:text-5xl">Results</h1>
          <p className="max-w-2xl text-base leading-relaxed">
            <span className="text-ink">Every number on this page comes from the published results file.</span>{" "}
            <span className="text-mute">
              Intervals are 95% unless stated. Where intervals overlap, the difference is not confirmed.
            </span>
          </p>
        </header>

        <MetaBar
          items={[
            { label: "Version (commit)", value: meta.commit.slice(0, 12), title: meta.commit },
            { label: "Config hash", value: meta.configSha256.slice(0, 12), title: meta.configSha256 },
            { label: "Global seed", value: meta.seed },
            { label: "Python", value: meta.python },
            { label: "Haiku model", value: models.haiku.id },
            { label: "Luna model", value: models.luna.id },
            { label: "Evidence date", value: `${results.evidence.date} (${results.evidence.commit})` },
          ]}
        />

        <section aria-label="Evidence strip" className="grid gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-2 lg:grid-cols-4">
          {evidenceCells.map((c) => (
            <div key={c.label} className="flex flex-col gap-2 bg-card p-4">
              <div className="flex items-center justify-between gap-2">
                <span className="eyebrow">{c.label}</span>
                <EvidenceTag kind="measured" />
              </div>
              <Reel value={c.value} className="font-display tabnum text-2xl" />
              <div className="text-xs text-mute">{c.sub}</div>
            </div>
          ))}
        </section>

        <div className="lg:grid lg:grid-cols-[14rem_1fr] lg:gap-10">
          <Contents items={sections} label="Contents" />

          <div className="min-w-0 space-y-16">
            <section id="ledger" aria-labelledby="ledger-title" className="scroll-mt-30 sm:scroll-mt-24 space-y-5">
              <div className="flex flex-wrap items-end justify-between gap-4">
                <div className="space-y-2">
                  <ScrambleTitle id="ledger-title" className="font-display text-2xl">Results ledger</ScrambleTitle>
                  <p className="max-w-3xl text-sm text-mute">
                    One row per headline measurement. Evidence says how much stands behind each number: estimated
                    values are fitted curves, measured values are counts and checks, predicted values are set in the
                    benchmark design. See{" "}
                    <Link href="/docs#evidence" className="text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink">
                      how the labels are read
                    </Link>
                    .
                  </p>
                </div>
                <LedgerExport rows={ledger} citation={citation} meta={{ commit: meta.commit, config_sha256: meta.configSha256, seed: meta.seed }} />
              </div>
              <LedgerTable rows={ledger} />
            </section>

            <section id="headline" aria-labelledby="headline-title" className="scroll-mt-30 sm:scroll-mt-24 space-y-5">
              <ScrambleTitle id="headline-title" className="font-display text-2xl">Headline pointbreaks</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">
                The pointbreak is the pipe count where each model&apos;s fitted accuracy drops to 50 percent, at a
                crossing rate of 0.3. Each model&apos;s clean and degraded intervals overlap, and the two models overlap
                under the same condition. Haiku clean and Luna degraded do not.
              </p>
              <Fig>Pointbreak curves, Haiku and Luna, clean and degraded renders</Fig>
              <ChartDownload name="pointbreak-curves.png">
                <PointbreakPanel fits={fits} animate={false} variant="full" />
              </ChartDownload>
            </section>

            <section id="coefficients" aria-labelledby="coef-title" className="scroll-mt-30 sm:scroll-mt-24 space-y-5">
              <ScrambleTitle id="coef-title" className="font-display text-2xl">Fitted coefficients with 95% intervals</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">
                Only pipe count shows an effect. Crossing and degradation include zero in their 95% intervals, so
                neither is a confirmed effect. Each model was fitted on {results.fits.haiku.n} calls.
              </p>
              <Fig>Fitted coefficients with 95% intervals, dashed line at zero</Fig>
              <div className="grid gap-6 xl:grid-cols-2">
                {(["haiku", "luna"] as const).map((k) => (
                  <Card key={k}>
                    <h3 className="font-medium" style={{ color: COLOR[k] }}>
                      {k === "haiku" ? "Haiku" : "Luna"} ({models[k].id})
                    </h3>
                    <div className="mt-4">
                      <IntervalPlot rows={coefRows(k)} min={-8} max={6} ticks={coefTicks} zero />
                    </div>
                  </Card>
                ))}
              </div>
            </section>

            <section id="pilot" aria-labelledby="pilot-title" className="scroll-mt-30 sm:scroll-mt-24 space-y-5">
              <ScrambleTitle id="pilot-title" className="font-display text-2xl">Pilot</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">
                A small early check with 5 easy and 5 hard tasks per model. It is too small to read on its own. It
                shows the accuracy drop from easy to hard that the main run tests.
              </p>
              <ScrollBox>
                <table className="tabnum w-full min-w-[30rem] text-left text-sm">
                  <caption className="sr-only">Pilot accuracy by model and difficulty</caption>
                  <thead className="bg-surface-2 text-xs font-medium text-mute">
                    <tr>
                      <th scope="col" className="px-3 py-2.5 font-medium">Model</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">Easy</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">Hard</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">Flat across tiers</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(["haiku", "luna"] as const).map((k) => (
                      <tr key={k} className="border-t border-line">
                        <th scope="row" className="px-3 py-2.5 font-medium" style={{ color: COLOR[k] }}>
                          {k === "haiku" ? "Haiku" : "Luna"}
                        </th>
                        <td className="px-3 py-2.5">
                          {pct(results.pilot[k].easy.accuracy)} ({results.pilot[k].easy.n} tasks)
                        </td>
                        <td className="px-3 py-2.5">
                          {pct(results.pilot[k].hard.accuracy)} ({results.pilot[k].hard.n} tasks)
                        </td>
                        <td className="px-3 py-2.5">{results.pilot[k].flat ? "Yes" : "No"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </ScrollBox>
            </section>

            <section id="ablation" aria-labelledby="ablation-title" className="scroll-mt-30 sm:scroll-mt-24 space-y-5">
              <ScrambleTitle id="ablation-title" className="font-display text-2xl">Ablation: image, text and code</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">
                Each arm has n=30 tasks. The two image arms overlap: Haiku {pct(ab.vision.haiku.accuracy)} and Luna{" "}
                {pct(ab.vision.luna.accuracy)} have intervals that overlap, so the image arms do not separate the
                models. In the text arm Luna is higher ({pct(ab.text.luna.accuracy)} against{" "}
                {pct(ab.text.haiku.accuracy)}), but the two intervals still overlap slightly. The code arm was run on one
                model only.
              </p>
              <Fig>Ablation accuracy with 95% Wilson intervals, by arm</Fig>
              <Card>
                <IntervalPlot rows={ablationRows} min={0} max={1} ticks={pctTicks} bars />
              </Card>
            </section>

            <section id="attribution" aria-labelledby="attr-title" className="scroll-mt-30 sm:scroll-mt-24 space-y-5">
              <ScrambleTitle id="attr-title" className="font-display text-2xl">Failure attribution</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">
                Counts of wrong answers, by the failure class a reviewer assigned. The exclusive classes add up to each
                model&apos;s wrong answers. The consistent-with block is not exclusive: one failure can match several
                classes.
              </p>
              <div className="grid gap-4 md:grid-cols-2">
                <Card>
                  <h3 className="font-medium">Exclusive classes</h3>
                  <div className="mt-3 grid gap-4 sm:grid-cols-2">
                    <ClassCounts model="Haiku" data={attr.haiku.exclusive} />
                    <ClassCounts model="Luna" data={attr.luna.exclusive} />
                  </div>
                </Card>
                <Card>
                  <h3 className="font-medium">Consistent with (not exclusive)</h3>
                  <div className="mt-3 grid gap-4 sm:grid-cols-2">
                    <ClassCounts model="Haiku" data={attr.haiku.consistent} />
                    <ClassCounts model="Luna" data={attr.luna.consistent} />
                  </div>
                </Card>
              </div>
              <Notice>
                Identifiability: the output does not show which class caused a failure. A wrong fixture list can fit a
                valve misread, a label error or a crossing read as a joint, so the counts above are readings, not
                proof.
              </Notice>
              <div className="space-y-4">
                <h3 className="font-medium">Summaries of failure classes</h3>
                <Notice tone="warn">
                  These summaries were written by a model. They have not yet been checked by a person.
                </Notice>
                <p className="text-sm text-mute">
                  Summaries are written for three classes only. Crossing read as joint and Valve ignored have counts but no summary.
                </p>
                <ul className="grid gap-4 md:grid-cols-2">
                  {Object.entries(summaries).map(([k, s]) => (
                    <li key={k}>
                      <Card className="h-full">
                        <div className="flex flex-wrap items-center gap-2">
                          <h4 className="font-medium">{classNames[k] ?? k}</h4>
                          <Badge tone="warn">Model-written</Badge>
                        </div>
                        <p className="mt-2 text-sm">{s.summary}</p>
                        <p className="mt-3 text-xs text-mute">
                          Example tasks: <span className="font-mono">{s.examples.slice(0, 4).join(", ")}</span>
                        </p>
                      </Card>
                    </li>
                  ))}
                </ul>
              </div>
            </section>

            <section id="phrasing" aria-labelledby="phrasing-title" className="scroll-mt-30 sm:scroll-mt-24 space-y-5">
              <ScrambleTitle id="phrasing-title" className="font-display text-2xl">Phrasing test: formal and casual</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">
                The same tasks were asked in a formal and a casual wording, with n=30. Gap is formal minus casual. Neither
                model shows a significant gap at this sample size.
              </p>
              <ScrollBox>
                <table className="tabnum w-full min-w-[36rem] text-left text-sm">
                  <caption className="sr-only">Formal and casual accuracy with the gap, interval and p-value</caption>
                  <thead className="bg-surface-2 text-xs font-medium text-mute">
                    <tr>
                      <th scope="col" className="px-3 py-2.5 font-medium">Model</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">Formal</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">Casual</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">Gap</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">95% interval on gap</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">p-value</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(["haiku", "luna"] as const).map((k) => {
                      const p = results.phrasing[k];
                      return (
                        <tr key={k} className="border-t border-line">
                          <th scope="row" className="px-3 py-2.5 font-medium" style={{ color: COLOR[k] }}>
                            {k === "haiku" ? "Haiku" : "Luna"}
                          </th>
                          <td className="px-3 py-2.5">{pct(p.formal)}</td>
                          <td className="px-3 py-2.5">{pct(p.casual)}</td>
                          <td className="px-3 py-2.5">{(p.gap * 100).toFixed(1)} points</td>
                          <td className="px-3 py-2.5">
                            {(p.ci95[0] * 100).toFixed(1)} to {(p.ci95[1] * 100).toFixed(1)} points
                          </td>
                          <td className="px-3 py-2.5">{p.p_value.toFixed(2)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </ScrollBox>
            </section>

            <section id="validators" aria-labelledby="validators-title" className="scroll-mt-30 sm:scroll-mt-24 space-y-5">
              <ScrambleTitle id="validators-title" className="font-display text-2xl">Validators</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">Checks run on the benchmark before and during the main run.</p>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                <Stat
                  label="Answer check"
                  value={<Reel value={v.answerCheck.ok ? "Pass" : "Fail"} />}
                  sub={`${v.answerCheck.checked} answers checked, ${v.answerCheck.mismatches.length} mismatches`}
                />
                <Stat
                  label="Rebuild hashes"
                  value={<Reel value={v.rebuild.ok ? "Pass" : "Fail"} />}
                  sub={`${v.rebuild.n} scenes rebuilt from their seeds`}
                />
                <Stat
                  label="Blind baseline"
                  value={<Reel value={`${pct(v.blindBaseline.haiku.accuracy)} / ${pct(v.blindBaseline.luna.accuracy)}`} />}
                  sub={`Answers without the image, n=${v.blindBaseline.haiku.n} each`}
                />
                <Stat label="Mutation test" value={<Reel value={`${v.mutation.killed} of ${v.mutation.total}`} />} sub="Deliberate bugs caught" />
                <Stat
                  label="Rejected scenes"
                  value={<Reel value={(v.rejections.trivial_answer + v.rejections.overpass_short + v.rejections.render_clash).toLocaleString("en-US")} />}
                  sub={`${v.rejections.trivial_answer.toLocaleString("en-US")} trivial answer, ${v.rejections.overpass_short} overpass too short, ${v.rejections.render_clash} render clash`}
                />
              </div>
            </section>

            <section id="calibration" aria-labelledby="cal-title" className="scroll-mt-30 sm:scroll-mt-24 space-y-5">
              <ScrambleTitle id="cal-title" className="font-display text-2xl">Calibration</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">
                Brier score on {results.calibration.haiku.n} scenes per model. Lower is better. This sample is small, so
                treat the gap as weak evidence.
              </p>
              <div className="grid gap-4 sm:grid-cols-2">
                <Stat label="Haiku Brier score" value={<Reel value={results.calibration.haiku.brier.toFixed(3)} />} />
                <Stat label="Luna Brier score" value={<Reel value={results.calibration.luna.brier.toFixed(3)} />} />
              </div>
              <Fig>Reliability diagram, predicted against observed accuracy</Fig>
              <ReliabilityPlot
                series={[
                  { name: "Haiku", color: COLOR.haiku, bins: results.calibration.haiku.bins },
                  { name: "Luna", color: COLOR.luna, bins: results.calibration.luna.bins },
                ]}
              />
            </section>

            <section id="provenance" aria-labelledby="prov-title" className="scroll-mt-30 sm:scroll-mt-24 space-y-5">
              <ScrambleTitle id="prov-title" className="font-display text-2xl">Benchmark provenance</ScrambleTitle>
              <Card>
                <dl className="grid gap-x-6 gap-y-3 text-sm sm:grid-cols-[10rem_1fr]">
                  <dt className="text-mute">Config hash</dt>
                  <dd className="break-all font-mono text-xs">{results.manifest.config_sha256}</dd>
                  <dt className="text-mute">Commit</dt>
                  <dd className="break-all font-mono text-xs">{results.manifest.git_commit}</dd>
                  <dt className="text-mute">Global seed</dt>
                  <dd className="tabnum">{results.manifest.global_seed}</dd>
                  <dt className="text-mute">Python</dt>
                  <dd className="tabnum">{results.manifest.python}</dd>
                  <dt className="text-mute">Haiku model</dt>
                  <dd className="font-mono text-xs">{models.haiku.id}</dd>
                  <dt className="text-mute">Luna model</dt>
                  <dd className="font-mono text-xs">{models.luna.id}</dd>
                </dl>
              </Card>
              <div className="grid gap-4 sm:grid-cols-2">
                <Stat label="Haiku parse failures" value={<Reel value={String(m.haiku.parse_fail)} />} sub="Counted as wrong" />
                <Stat label="Luna parse failures" value={<Reel value={String(m.luna.parse_fail)} />} sub="Counted as wrong" />
              </div>
            </section>

            <section id="limitations" aria-labelledby="lim-title" className="scroll-mt-30 sm:scroll-mt-24 space-y-5">
              <ScrambleTitle id="lim-title" className="font-display text-2xl">Limitations</ScrambleTitle>
              <ul className="list-disc space-y-2 pl-5 text-sm">
                <li>Parse failures count as wrong: {m.haiku.parse_fail} for Haiku and {m.luna.parse_fail} for Luna.</li>
                <li>One task family and two models. The results do not generalise to other models or diagrams.</li>
                <li>Scenes above 48 pipes are not stable against earlier generator versions.</li>
                <li>The OCR legibility check was not used, so label legibility is not measured.</li>
                <li>The hand check and the summary check have not yet been done by a person.</li>
                <li>Some intervals overlap, so pointbreaks are estimates, not measured thresholds.</li>
              </ul>
            </section>
          </div>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
