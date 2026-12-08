import Link from "next/link";
import type { Metadata } from "next";
import { ChartDownload } from "@/components/data/ChartDownload";
import { Contents } from "@/components/data/Contents";
import { EnvelopeCurves, RegionStrip, type Curve, type EnvelopeSeries, type RegionRow } from "@/components/data/EnvelopePlot";
import { IntervalPlot, type PlotRow } from "@/components/data/IntervalPlot";
import { LedgerExport } from "@/components/data/LedgerExport";
import { LedgerTable } from "@/components/data/LedgerTable";
import { MetaBar } from "@/components/data/MetaBar";
import { ReliabilityPlot } from "@/components/data/ReliabilityPlot";
import { ScrollBox } from "@/components/data/ScrollBox";
import { SweepLines, type SweepSeries } from "@/components/data/SweepLines";
import { citation, ledger, meta } from "@/components/data/ledger";
import { PointbreakPanel } from "@/components/charts/PointbreakPanel";
import { chartFits } from "@/components/charts/fits";
import { Badge, Card, EvidenceTag, Fig, Notice, Stat } from "@/components/ui";
import { Reel } from "@/components/ui/Reel";
import { SiteFooter } from "@/components/site/SiteFooter";
import { ScrambleTitle } from "@/components/site/ScrambleTitle";
import { SiteHeader } from "@/components/site/SiteHeader";
import { modelColor } from "@/lib/palette";
import { ticksBetween } from "@/lib/ticks";
import { getUser } from "@/lib/supabase/server";
import results from "@/data/results.json";

export const metadata: Metadata = {
  title: "Results | Pointbreak",
  description: "Pointbreaks, model comparison, reliability envelope, model forms, validators and limits for the Pointbreak benchmark.",
};

const COLOR = { haiku: "var(--haiku)", luna: "var(--luna)", codex: "var(--mute)" } as const;

const sections = [
  { id: "ledger", label: "Results ledger" },
  { id: "headline", label: "Headline pointbreaks" },
  { id: "coefficients", label: "Fitted coefficients" },
  { id: "comparison", label: "Model comparison" },
  { id: "forms", label: "Model forms" },
  { id: "envelope", label: "Reliability envelope" },
  { id: "sweeps", label: "Dial sweeps" },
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
const label = (alias: string) => results.comparison.rows.find((r) => r.alias === alias)?.label ?? alias;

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

const PARSE_FAIL_NOTE = "Parse failures count as wrong.";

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

const CI = (lo: number, hi: number, digits = 1) => `${lo.toFixed(digits)} to ${hi.toFixed(digits)}`;
const sign = (v: number, digits = 4) => `${v >= 0 ? "+" : ""}${v.toFixed(digits)}`;
const TH = "px-3 py-2.5 font-medium";

function ComparisonTable() {
  const rows = results.comparison.rows;
  return (
    <ScrollBox>
      <table className="tabnum w-full min-w-[44rem] text-left text-sm">
        <caption className="sr-only">Six models: pointbreak, holdout accuracy, Brier score, envelope points, cost and parse failures</caption>
        <thead className="bg-surface-2 text-xs font-medium text-mute">
          <tr>
            <th scope="col" className={TH}>Model</th>
            <th scope="col" className={TH}>Pinned model</th>
            <th scope="col" className={TH}>Pointbreak, 95% CI</th>
            <th scope="col" className={TH}>Holdout accuracy, 95% CI (n={results.sharedHoldout.points})</th>
            <th scope="col" className={TH}>Brier, own fit</th>
            <th scope="col" className={TH}>90 / 75 / 50% points</th>
            <th scope="col" className={TH}>Cache calls, USD</th>
            <th scope="col" className={TH}>Parse fail</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const t = r.envelope.targets;
            return (
              <tr key={r.alias} className="border-t border-line align-top">
                <th scope="row" className="px-3 py-2.5 font-medium" style={{ color: modelColor(r.alias) }}>
                  {r.label}
                  <span className="block text-xs font-normal text-mute">{r.family}</span>
                </th>
                <td className="break-all px-3 py-2.5 font-mono text-xs">{r.pinned_id}</td>
                <td className="px-3 py-2.5">
                  {r.primary_pointbreak.natural.toFixed(1)} pipes
                  <span className="block text-xs text-mute">
                    {CI(r.primary_pointbreak.natural_ci95[0], r.primary_pointbreak.natural_ci95[1])}
                  </span>
                </td>
                <td className="px-3 py-2.5">
                  {pct(r.shared_holdout.accuracy)}
                  <span className="block text-xs text-mute">
                    {pctRange(r.shared_holdout.wilson95[0], r.shared_holdout.wilson95[1])}
                  </span>
                </td>
                <td className="px-3 py-2.5">{r.shared_holdout.brier.toFixed(3)}</td>
                <td className="px-3 py-2.5 text-xs">
                  {[t["0.9"], t["0.75"], t["0.5"]].map((x) => x.natural.toFixed(1)).join(" / ")}
                  {t["0.9"].flags.lower ? <span className="block text-mute">90% point below range</span> : null}
                </td>
                <td className="px-3 py-2.5">
                  {r.cache.calls}
                  <span className="block text-xs text-mute">${r.cache.usd.toFixed(2)}</span>
                </td>
                <td className="px-3 py-2.5">{pct(r.parse_fail_rate)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </ScrollBox>
  );
}

function FormsTable() {
  const models = Object.entries(results.forms.models);
  return (
    <ScrollBox>
      <table className="tabnum w-full min-w-[44rem] text-left text-sm">
        <caption className="sr-only">Held-out Brier score by model form, with the paired difference from the additive form</caption>
        <thead className="bg-surface-2 text-xs font-medium text-mute">
          <tr>
            <th scope="col" className={TH}>Model</th>
            <th scope="col" className={TH}>Held-out n</th>
            <th scope="col" className={TH}>Additive</th>
            <th scope="col" className={TH}>Interaction</th>
            <th scope="col" className={TH}>Spline</th>
            <th scope="col" className={TH}>Interaction minus additive, 95% CI</th>
            <th scope="col" className={TH}>Spline minus additive, 95% CI</th>
            <th scope="col" className={TH}>Verdict</th>
          </tr>
        </thead>
        <tbody>
          {models.map(([alias, m]) => {
            const i = m.pairedVsAdditive.interaction;
            const s = m.pairedVsAdditive.spline;
            return (
              <tr key={m.label} className="border-t border-line">
                <th scope="row" className="px-3 py-2.5 font-medium" style={{ color: modelColor(alias) }}>
                  {m.label}
                  <span className="block text-xs font-normal text-mute">run: {m.run}</span>
                </th>
                <td className="px-3 py-2.5">{m.nHeldout}</td>
                <td className="px-3 py-2.5">{m.brier.additive.toFixed(3)}</td>
                <td className="px-3 py-2.5">{m.brier.interaction.toFixed(3)}</td>
                <td className="px-3 py-2.5">{m.brier.spline.toFixed(3)}</td>
                <td className="px-3 py-2.5">
                  {sign(i.mean_brier_diff)} <span className="text-xs text-mute">[{sign(i.ci95[0])}, {sign(i.ci95[1])}]</span>
                </td>
                <td className="px-3 py-2.5">
                  {sign(s.mean_brier_diff)} <span className="text-xs text-mute">[{sign(s.ci95[0])}, {sign(s.ci95[1])}]</span>
                </td>
                <td className="px-3 py-2.5">
                  <Badge tone={m.differs.length ? "warn" : "neutral"}>{m.differs.length ? "Forms differ" : "Cannot tell apart"}</Badge>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </ScrollBox>
  );
}

type Target = { natural: number; natural_ci95: number[]; flags: { lower: string | null } };
type EnvelopeModel = {
  label: string;
  nFit: number;
  settings: Array<{
    automateCertified: boolean;
    automateMaxPipes: number;
    regions: { high_reliability: number[] | null };
    escalation: { review: number[]; escalate: number[] };
    targets: Record<"0.5" | "0.75" | "0.9", Target>;
    curve: Curve;
  }>;
};
const envelopeRuns = results.envelope.runs as Record<string, Record<string, EnvelopeModel>>;
const mainEnvelope = Object.entries(envelopeRuns.main);
const extraEnvelope = Object.entries(envelopeRuns.extra);
const curveSeries = (entries: Array<[string, EnvelopeModel]>, dashed: boolean): EnvelopeSeries[] =>
  entries.map(([alias, m]) => ({
    name: m.label,
    color: modelColor(alias),
    dashed,
    curve: m.settings[0].curve as Curve,
  }));
const regionRows = (entries: Array<[string, EnvelopeModel]>): RegionRow[] =>
  entries.map(([alias, m]) => {
    const s = m.settings[0];
    return {
      name: m.label,
      color: modelColor(alias),
      automate: (s.regions.high_reliability as [number, number] | null) ?? null,
      review: s.escalation.review as [number, number],
      escalate: s.escalation.escalate as [number, number],
    };
  });

function EnvelopeTable() {
  const rows: Array<[string, EnvelopeModel]> = [...mainEnvelope, ...extraEnvelope];
  return (
    <ScrollBox>
      <table className="tabnum w-full min-w-[52rem] text-left text-sm">
        <caption className="sr-only">Pipe count at each accuracy target, clean render, with 95% intervals and range flags</caption>
        <thead className="bg-surface-2 text-xs font-medium text-mute">
          <tr>
            <th scope="col" className={TH}>Model</th>
            <th scope="col" className={TH}>50% point (research frontier)</th>
            <th scope="col" className={TH}>75% point</th>
            <th scope="col" className={TH}>90% point (policy example)</th>
            <th scope="col" className={TH}>Automate</th>
            <th scope="col" className={TH}>Fit n</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(([alias, m]) => {
            const s = m.settings[0];
            const cell = (k: "0.5" | "0.75" | "0.9") => {
              const t = s.targets[k];
              return (
                <>
                  {t.natural.toFixed(1)}
                  <span className="block text-xs text-mute">
                    {CI(t.natural_ci95[0], t.natural_ci95[1])}
                    {t.flags.lower ? ", lower bound below range" : ""}
                  </span>
                </>
              );
            };
            return (
              <tr key={alias} className="border-t border-line align-top">
                <th scope="row" className="px-3 py-2.5 font-medium" style={{ color: modelColor(alias) }}>
                  {m.label}
                </th>
                <td className="px-3 py-2.5">{cell("0.5")}</td>
                <td className="px-3 py-2.5">{cell("0.75")}</td>
                <td className="px-3 py-2.5">{cell("0.9")}</td>
                <td className="px-3 py-2.5 text-xs">
                  {s.automateCertified ? (
                    <Badge tone="warn">Certified to {s.automateMaxPipes.toFixed(1)} pipes</Badge>
                  ) : (
                    <Badge>Not certified</Badge>
                  )}
                </td>
                <td className="px-3 py-2.5">{m.nFit}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </ScrollBox>
  );
}

const sweepSeries = (dial: "crossing_rate" | "degradation"): SweepSeries[] =>
  Object.entries(results.sweeps.models).map(([alias, dials]) => ({
    name: label(alias),
    color: modelColor(alias),
    points: dials[dial].levels.map((l) => ({ value: l.value, acc: l.accuracy })),
  }));

const formRows: PlotRow[] = Object.entries(results.forms.models).flatMap(([alias, m]) =>
  (["interaction", "spline"] as const).map((form) => {
    const d = m.pairedVsAdditive[form];
    return {
      label: `${m.label}, ${form}`,
      value: d.mean_brier_diff,
      lo: d.ci95[0],
      hi: d.ci95[1],
      color: modelColor(alias),
      text: `${sign(d.mean_brier_diff)} [${sign(d.ci95[0])}, ${sign(d.ci95[1])}]`,
    };
  }),
);
const formMin = Math.floor(Math.min(...formRows.map((r) => r.lo)) * 100) / 100;
const formMax = Math.ceil(Math.max(...formRows.map((r) => r.hi)) * 100) / 100;
const formTicks = ticksBetween(formMin, formMax, 0.02).map((value) => ({ value, label: value.toFixed(2) }));

const sweepRows: PlotRow[] = Object.entries(results.sweeps.models).flatMap(([alias, dials]) =>
  (["crossing_rate", "degradation"] as const).map((dial) => {
    const d = dials[dial];
    return {
      label: `${label(alias)}, ${dial === "crossing_rate" ? "crossing rate" : "degradation"}`,
      value: d.slope_per_range,
      lo: d.slope_ci95[0],
      hi: d.slope_ci95[1],
      color: modelColor(alias),
      text: `${d.slope_per_range.toFixed(2)}, 95% ${range(d.slope_ci95[0], d.slope_ci95[1])}${d.ci_includes_zero ? ", includes zero" : ""}`,
    };
  }),
);

const v = results.validators;
const versions = Object.entries(v.answerCheck.versions);
const answersChecked = versions.reduce((s, [, b]) => s + b.checked, 0);
const answerMismatches = versions.reduce((s, [, b]) => s + b.mismatches.length, 0);
const blindMax = Math.max(v.blindBaseline.haiku.accuracy, v.blindBaseline.luna.accuracy);
const killedCategories = v.mutation.categories.length;
const truncated = results.truncation.models;

export default async function ResultsPage() {
  const signedIn = Boolean(await getUser());
  const fits = chartFits();
  const models = results.models;
  const m = results.metrics;
  const comparison = results.comparison.rows;
  const forms = results.forms;

  const evidenceCells = [
    {
      label: "Answer check",
      value: answerMismatches === 0 ? "Pass" : "Fail",
      sub: `${answersChecked} answers across ${versions.length} benchmark versions, ${answerMismatches} mismatches`,
    },
    { label: "Rebuild hashes", value: v.rebuild.ok ? "Pass" : "Fail", sub: `${v.rebuild.n} scenes rebuilt from seeds` },
    {
      label: "Mutation test",
      value: `${v.mutation.killed} of ${v.mutation.total}`,
      sub: `Deliberate bugs caught, in ${killedCategories} categories`,
    },
    {
      label: "Blind baseline",
      value: `${pct(v.blindBaseline.haiku.accuracy)} / ${pct(v.blindBaseline.luna.accuracy)}`,
      sub: `Answers without the image, n=${v.blindBaseline.haiku.n} each`,
    },
  ];

  return (
    <>
      <SiteHeader signedIn={signedIn} />
      <main id="main" tabIndex={-1} className="mx-auto w-full min-w-0 max-w-6xl space-y-10 px-4 py-10 outline-none">
        <header className="space-y-4">
          <h1 className="font-display text-4xl tracking-tight sm:text-5xl">Results</h1>
          <p className="max-w-2xl text-base leading-relaxed">
            <span className="text-ink">Every number on this page comes from the published results files.</span>{" "}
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
            { label: "Models compared", value: `${comparison.length} (${comparison.map((r) => r.label).join(", ")})` },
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
            <section id="ledger" aria-labelledby="ledger-title" className="space-y-5">
              <div className="flex flex-wrap items-end justify-between gap-4">
                <div className="space-y-2">
                  <ScrambleTitle id="ledger-title" className="font-display text-2xl">Results ledger</ScrambleTitle>
                  <p className="max-w-3xl text-sm text-mute">
                    One row per headline measurement. Evidence says how much stands behind each number: estimated
                    values are fitted curves, measured values are counts and checks, predicted values are set in the
                    benchmark design. See{" "}
                    <Link href="/docs#evidence" className="py-3 text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink">
                      how the labels are read
                    </Link>
                    .
                  </p>
                </div>
                <LedgerExport rows={ledger} citation={citation} meta={{ commit: meta.commit, config_sha256: meta.configSha256, seed: meta.seed }} />
              </div>
              <LedgerTable rows={ledger} />
            </section>

            <section id="headline" aria-labelledby="headline-title" className="space-y-5">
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

            <section id="coefficients" aria-labelledby="coef-title" className="space-y-5">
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

            <section id="comparison" aria-labelledby="comparison-title" className="space-y-5">
              <ScrambleTitle id="comparison-title" className="font-display text-2xl">Model comparison</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">
                {comparison.length} models on the same benchmark design. Pointbreak is the clean-render pipe count at 50%
                with a 95% bootstrap interval. Holdout accuracy is measured on the same {results.sharedHoldout.points} shared
                points for every model, with a Wilson interval.
              </p>
              <Fig>Pointbreak with 95% intervals, clean render, all models</Fig>
              <Card>
                <IntervalPlot
                  rows={comparison.map((r) => ({
                    label: r.label,
                    value: r.primary_pointbreak.natural,
                    lo: r.primary_pointbreak.natural_ci95[0],
                    hi: r.primary_pointbreak.natural_ci95[1],
                    color: modelColor(r.alias),
                    text: `${r.primary_pointbreak.natural.toFixed(1)} pipes, 95% ${CI(r.primary_pointbreak.natural_ci95[0], r.primary_pointbreak.natural_ci95[1])}`,
                  }))}
                  min={0}
                  max={80}
                  ticks={[0, 20, 40, 60, 80].map((value) => ({ value, label: String(value) }))}
                  grow
                />
              </Card>
              <Fig>Holdout accuracy with 95% Wilson intervals, shared holdout</Fig>
              <Card>
                <IntervalPlot
                  rows={comparison.map((r) => ({
                    label: r.label,
                    value: r.shared_holdout.accuracy,
                    lo: r.shared_holdout.wilson95[0],
                    hi: r.shared_holdout.wilson95[1],
                    color: modelColor(r.alias),
                    text: `${pct(r.shared_holdout.accuracy)} of ${r.shared_holdout.n}, 95% ${pctRange(r.shared_holdout.wilson95[0], r.shared_holdout.wilson95[1])}`,
                  }))}
                  min={0}
                  max={1}
                  ticks={pctTicks}
                  grow
                />
              </Card>
              <ComparisonTable />
              <Notice>
                Run calls on disk: {comparison.map((r) => `${r.label} ${r.calls_on_disk.run}`).join(", ")}. Parse failures
                count as wrong, so they lower accuracy and can lower the pointbreak. Holdout Brier is each model&apos;s own
                fit scored on the shared points.
              </Notice>
            </section>

            <section id="forms" aria-labelledby="forms-title" className="space-y-5">
              <ScrambleTitle id="forms-title" className="font-display text-2xl">Model forms: additive, interaction, spline</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">
                Each model is refitted in three forms and scored on held-out calls. Additive is the current fit. The
                interaction form adds the pairwise products of the dials. The spline form bends each dial. A form counts
                as different only when its paired Brier difference from additive has a 95% interval that excludes zero.
              </p>
              <FormsTable />
              <Fig>Held-out Brier difference from additive, 95% interval. Each band grows from its estimate; the zero line is no difference.</Fig>
              <Card>
                <IntervalPlot rows={formRows} min={formMin} max={formMax} ticks={formTicks} zero grow />
              </Card>
              <div className="grid gap-4 sm:grid-cols-2">
                <Stat
                  label="Interaction test, Haiku"
                  value={<Reel value={`p = ${results.interaction.haiku.p_value.toFixed(2)}`} />}
                  sub={results.interaction.haiku.keep ? "Kept" : "Not kept, in-sample likelihood ratio"}
                />
                <Stat
                  label="Interaction test, Luna"
                  value={<Reel value={`p = ${results.interaction.luna.p_value.toFixed(2)}`} />}
                  sub={results.interaction.luna.keep ? "Kept" : "Not kept, in-sample likelihood ratio"}
                />
              </div>
              <Notice tone="warn">
                Verdict: {forms.verdict} Each model has two uncorrected paired comparisons, so a single flag is weak
                evidence.
              </Notice>
            </section>

            <section id="envelope" aria-labelledby="envelope-title" className="space-y-5">
              <ScrambleTitle id="envelope-title" className="font-display text-2xl">Reliability envelope</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">
                The envelope is the pipe count at which each fitted curve falls to a target accuracy, with a 95% interval.
                The 50% point is the research frontier. The 90% point is a policy example, not a guarantee. {results.envelope.disclaimer}
              </p>
              <Fig>Fitted accuracy against pipes, clean render, shaded 95% band. Dashed lines are targets.</Fig>
              <Card>
                <EnvelopeCurves series={curveSeries(mainEnvelope, false)} label="Fitted accuracy against pipe count for Haiku and Luna, clean render, with 95% bands and target lines" />
              </Card>
              <Fig>Extra models, same axes. Dashed lines show the fitted curve for each model.</Fig>
              <Card>
                <EnvelopeCurves series={curveSeries(extraEnvelope, true)} label="Fitted accuracy against pipe count for Gemini, Gemma, Llama 4 and Qwen, clean render" />
              </Card>
              <Fig>Regions from the 50% point and the automate rule. Escalation is illustrative.</Fig>
              <Card>
                <RegionStrip rows={[...regionRows(mainEnvelope), ...regionRows(extraEnvelope)]} lo={results.range.nPipes[0]} hi={results.range.nPipes[1]} />
              </Card>
              <EnvelopeTable />
              <Notice tone="warn">{results.envelope.escalationNote}</Notice>
              <Notice>
                Qwen is certified for the automate band. That certificate rests on a fit of {results.envelope.runs.extra.qwen.nFit} search
                calls and a held-out accuracy of {pct(comparison.find((r) => r.alias === "qwen")?.shared_holdout.accuracy ?? 0)}, so
                treat it as unconfirmed until more calls land.
              </Notice>
            </section>

            <section id="sweeps" aria-labelledby="sweeps-title" className="space-y-5">
              <ScrambleTitle id="sweeps-title" className="font-display text-2xl">Dial sweeps</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">
                Each dial is swept with the other held fixed (crossing rate at 0.3 for degradation, degradation at 0 for
                crossing rate). The value is the logit change across the full dial range, from a fit on {results.sweeps.n_pipes} pipe
                count tasks at {results.sweeps.per_level} tasks per level. A band that includes zero is no measured effect.
              </p>
              <Fig>Accuracy at each dial level, other dial fixed. Lines draw in dial order.</Fig>
              <Card className="grid gap-6 md:grid-cols-2">
                <SweepLines series={sweepSeries("crossing_rate")} xMin={0} xMax={0.6} xTicks={[0, 0.15, 0.3, 0.45, 0.6]} xLabel="Crossing rate (degradation 0)" label="Accuracy against crossing rate, degradation fixed at 0, Haiku and Luna" />
                <SweepLines series={sweepSeries("degradation")} xMin={0} xMax={1} xTicks={[0, 0.25, 0.5, 0.75, 1]} xLabel="Degradation (crossing rate 0.3)" label="Accuracy against degradation, crossing rate fixed at 0.3, Haiku and Luna" />
              </Card>
              <div className="flex gap-5 text-xs">
                {sweepSeries("crossing_rate").map((s) => (
                  <span key={s.name} style={{ color: s.color }}>{s.name}</span>
                ))}
              </div>
              <Fig>Logit slope per full dial range, with 95% intervals, dashed line at zero</Fig>
              <Card>
                <IntervalPlot rows={sweepRows} min={-6} max={4} ticks={[-6, -4, -2, 0, 2, 4].map((value) => ({ value, label: String(value) }))} zero />
              </Card>
            </section>

            <section id="pilot" aria-labelledby="pilot-title" className="space-y-5">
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
                      <th scope="col" className={TH}>Model</th>
                      <th scope="col" className={TH}>Easy</th>
                      <th scope="col" className={TH}>Hard</th>
                      <th scope="col" className={TH}>Flat across tiers</th>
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

            <section id="ablation" aria-labelledby="ablation-title" className="space-y-5">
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

            <section id="attribution" aria-labelledby="attr-title" className="space-y-5">
              <ScrambleTitle id="attr-title" className="font-display text-2xl">Failure attribution</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">
                Counts of wrong answers, by the failure class a fixed rule assigns. The exclusive classes add up to each
                model&apos;s wrong answers that parsed (parse failures are counted separately). The consistent-with block is not exclusive: one failure can match several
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
                  These summaries were written by a model. They have not yet been checked by a person. The summary audit
                  on the <Link href="/handcheck" className="underline decoration-line-strong underline-offset-4 hover:decoration-ink">hand check page</Link>{" "}
                  is the place to check them.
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

            <section id="phrasing" aria-labelledby="phrasing-title" className="space-y-5">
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
                      <th scope="col" className={TH}>Model</th>
                      <th scope="col" className={TH}>Formal</th>
                      <th scope="col" className={TH}>Casual</th>
                      <th scope="col" className={TH}>Gap</th>
                      <th scope="col" className={TH}>95% interval on gap</th>
                      <th scope="col" className={TH}>p-value</th>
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

            <section id="validators" aria-labelledby="validators-title" className="space-y-5">
              <ScrambleTitle id="validators-title" className="font-display text-2xl">Validators</ScrambleTitle>
              <p className="max-w-3xl text-sm text-mute">
                Checks run on the benchmark before and during the main run. Any failed stage stops the pipeline: rebuild,
                answer, independent solver, blind baseline and validate. Each benchmark version is checked on its own.
              </p>
              <ScrollBox>
                <table className="tabnum w-full min-w-[40rem] text-left text-sm">
                  <caption className="sr-only">Answer check and independent solver result for each benchmark version</caption>
                  <thead className="bg-surface-2 text-xs font-medium text-mute">
                    <tr>
                      <th scope="col" className={TH}>Benchmark</th>
                      <th scope="col" className={TH}>Family answers checked</th>
                      <th scope="col" className={TH}>Family mismatches</th>
                      <th scope="col" className={TH}>Independent solver agrees</th>
                      <th scope="col" className={TH}>Note</th>
                    </tr>
                  </thead>
                  <tbody>
                    {versions.map(([name, b]) => {
                      const ind = b.independent as { checked: number; mismatches: unknown[]; note?: string; partial?: unknown[] };
                      return (
                        <tr key={name} className="border-t border-line align-top">
                          <th scope="row" className="px-3 py-2.5 font-mono text-xs font-medium">{name}</th>
                          <td className="px-3 py-2.5">{b.checked}</td>
                          <td className="px-3 py-2.5">{b.mismatches.length}</td>
                          <td className="px-3 py-2.5">
                            {ind.checked - ind.mismatches.length} of {ind.checked}
                          </td>
                          <td className="px-3 py-2.5 text-xs text-mute">
                            {ind.note ?? (ind.partial?.length ? `${ind.partial.length} records checked by reachability only` : "Exact")}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </ScrollBox>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                <Stat
                  label="Rebuild hashes"
                  value={<Reel value={v.rebuild.ok ? "Pass" : "Fail"} />}
                  sub={`${v.rebuild.n} scenes rebuilt from their seeds`}
                />
                <Stat
                  label="Blind baseline"
                  value={<Reel value={`${pct(v.blindBaseline.haiku.accuracy)} / ${pct(v.blindBaseline.luna.accuracy)}`} />}
                  sub={`Answers without the image, n=${v.blindBaseline.haiku.n} each; highest ${pct(blindMax)}`}
                />
                <Stat label="Mutation test" value={<Reel value={`${v.mutation.killed} of ${v.mutation.total}`} />} sub={`Deliberate bugs caught in ${killedCategories} categories`} />
                <Stat
                  label="Rejected scenes"
                  value={<Reel value={(v.rejections.trivial_answer + v.rejections.overpass_short + v.rejections.render_clash).toLocaleString("en-US")} />}
                  sub={`${v.rejections.trivial_answer.toLocaleString("en-US")} trivial answer, ${v.rejections.overpass_short} overpass too short, ${v.rejections.render_clash} render clash`}
                />
                <Stat
                  label="Label legibility (OCR)"
                  value={<Reel value={`${v.ocr.flagged} of ${v.ocr.checked} flagged`} />}
                  sub={`Tesseract ${v.ocr.tesseract} on benchmark v1`}
                />
                <Stat label="Hand check" value={<Reel value="Open" />} sub="Trace 10 images and audit 30 summaries in your browser" />
              </div>
              <div className="space-y-3">
                <h3 className="font-medium">Mutation categories</h3>
                <ScrollBox>
                  <table className="tabnum w-full min-w-[28rem] text-left text-sm">
                    <caption className="sr-only">Deliberate bugs caught, grouped by category</caption>
                    <thead className="bg-surface-2 text-xs font-medium text-mute">
                      <tr>
                        <th scope="col" className={TH}>Category</th>
                        <th scope="col" className={TH}>Caught</th>
                      </tr>
                    </thead>
                    <tbody>
                      {v.mutation.categories.map((c) => (
                        <tr key={c.name} className="border-t border-line">
                          <th scope="row" className="px-3 py-2.5 font-medium">{c.name}</th>
                          <td className="px-3 py-2.5">
                            {c.killed} of {c.total}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </ScrollBox>
              </div>
              <div className="space-y-3">
                <h3 className="font-medium">Truncation rerun</h3>
                <p className="max-w-3xl text-sm text-mute">
                  Calls that hit the token cap were rerun with a higher cap. The rerun is informational: the pointbreaks
                  above still use the original calls.
                </p>
                <ScrollBox>
                  <table className="tabnum w-full min-w-[34rem] text-left text-sm">
                    <caption className="sr-only">Truncated calls rerun with a higher token cap, by model</caption>
                    <thead className="bg-surface-2 text-xs font-medium text-mute">
                      <tr>
                        <th scope="col" className={TH}>Model</th>
                        <th scope="col" className={TH}>Calls rerun</th>
                        <th scope="col" className={TH}>Parsed</th>
                        <th scope="col" className={TH}>Correct</th>
                        <th scope="col" className={TH}>Cost, USD</th>
                        <th scope="col" className={TH}>Refit matches main fit</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(["haiku", "luna"] as const).map((k) => (
                        <tr key={k} className="border-t border-line">
                          <th scope="row" className="px-3 py-2.5 font-medium" style={{ color: COLOR[k] }}>{k === "haiku" ? "Haiku" : "Luna"}</th>
                          <td className="px-3 py-2.5">{truncated[k].n}</td>
                          <td className="px-3 py-2.5">{truncated[k].parsed}</td>
                          <td className="px-3 py-2.5">{truncated[k].correct}</td>
                          <td className="px-3 py-2.5">{truncated[k].cost_usd.toFixed(2)}</td>
                          <td className="px-3 py-2.5">{truncated[k].refit_matches_main_fits_json ? "Yes" : "No"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </ScrollBox>
              </div>
            </section>

            <section id="calibration" aria-labelledby="cal-title" className="space-y-5">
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

            <section id="provenance" aria-labelledby="prov-title" className="space-y-5">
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
                  <dt className="text-mute">Shared holdout</dt>
                  <dd className="tabnum">
                    {results.sharedHoldout.points} points, design {results.sharedHoldout.design}, seed {results.sharedHoldout.seed}
                  </dd>
                  <dt className="text-mute">Spend, last paid batch</dt>
                  <dd className="tabnum">
                    ${results.spend.usage_delta_account_usd.toFixed(2)} on the account for the shared holdout and Llama 4
                    search (task cap ${results.spend.cap_usd_for_this_task.toFixed(2)})
                  </dd>
                </dl>
              </Card>
              <div className="grid gap-4 sm:grid-cols-2">
                <Stat label="Haiku parse failures" value={<Reel value={String(m.haiku.parse_fail)} />} sub="Counted as wrong" />
                <Stat label="Luna parse failures" value={<Reel value={String(m.luna.parse_fail)} />} sub="Counted as wrong" />
              </div>
            </section>

            <section id="limitations" aria-labelledby="lim-title" className="space-y-5">
              <ScrambleTitle id="lim-title" className="font-display text-2xl">Limitations</ScrambleTitle>
              <ul className="list-disc space-y-2 pl-5 text-sm">
                <li>
                  {PARSE_FAIL_NOTE} Haiku {m.haiku.parse_fail}, Luna {m.luna.parse_fail}, Llama 4{" "}
                  {pct(comparison.find((r) => r.alias === "llama4")?.parse_fail_rate ?? 0)}, Qwen{" "}
                  {pct(comparison.find((r) => r.alias === "qwen")?.parse_fail_rate ?? 0)}.
                </li>
                <li>One task family (pipe networks). The circuit family has a pilot only, with no search, so it has no results.</li>
                <li>
                  {comparison.length} models. The shared holdout has {results.sharedHoldout.points} points per model. Run calls on
                  disk range from {Math.min(...comparison.map((r) => r.calls_on_disk.run))} to {Math.max(...comparison.map((r) => r.calls_on_disk.run))} per model.
                </li>
                <li>Scenes above 48 pipes are not stable against earlier generator versions.</li>
                <li>
                  The OCR check covers benchmark v1 only and uses Tesseract on the host, not in the repository image. It
                  measures legibility of labels, not whether a model reads them.
                </li>
                <li>
                  Qwen is certified for the automate band from a fit of {results.envelope.runs.extra.qwen.nFit} calls. Treat it as unconfirmed.
                </li>
                <li>Some intervals overlap, so pointbreaks are estimates, not measured thresholds.</li>
                <li>Model forms: two uncorrected comparisons per model, so the forms verdict is weak evidence.</li>
                <li>Model-written text, such as failure summaries, has not yet been checked by a person. No hand check results are recorded here.</li>
              </ul>
            </section>
          </div>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
