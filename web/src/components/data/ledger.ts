import results from "@/data/results.json";
import type { LedgerRow, Unit } from "./types";

const MODEL = { haiku: "Haiku", luna: "Luna" } as const;
const pct = (v: number) => `${(v * 100).toFixed(0)}%`;

function num(unit: Unit, v: number) {
  if (unit === "share") return pct(v);
  if (unit === "score") return v.toFixed(3);
  if (unit === "pipes" || unit === "points") return v.toFixed(1);
  return String(v);
}

type Input = Omit<LedgerRow, "valueText" | "interval" | "lo" | "hi"> & {
  lo?: number | null;
  hi?: number | null;
  valueText?: string;
  interval?: string;
};

function row({ valueText, interval, lo = null, hi = null, ...r }: Input): LedgerRow {
  const suffix = r.unit === "points" ? " points" : "";
  return {
    ...r,
    lo,
    hi,
    valueText: valueText ?? (r.value === null ? "" : `${num(r.unit, r.value)}${suffix}`),
    interval:
      interval ?? (lo === null || hi === null ? "not reported" : `${num(r.unit, lo)} to ${num(r.unit, hi)}${suffix}`),
  };
}

const { fits, ablation, phrasing, metrics, calibration, validators, tiers, manifest, models } = results;

const rows: LedgerRow[] = [];

for (const k of ["haiku", "luna"] as const) {
  for (const deg of [0, 1]) {
    const p = fits[k].pointbreaks.find((x) => x.at.degradation === deg);
    if (!p) throw new Error(`missing pointbreak for ${k} at degradation ${deg}`);
    rows.push(
      row({
        measurement: `Pointbreak, ${deg ? "full degradation" : "clean render"} (crossing rate 0.3)`,
        model: MODEL[k],
        modelId: models[k].id,
        unit: "pipes",
        value: p.natural,
        lo: p.natural_ci95[0],
        hi: p.natural_ci95[1],
        evidence: "estimated",
        source: `results.json: fits.${k}.pointbreaks`,
      }),
    );
  }
}

for (const k of ["haiku", "luna"] as const) {
  rows.push(
    row({
      measurement: `Calibration, Brier score on ${calibration[k].n} scenes (lower is better)`,
      model: MODEL[k],
      modelId: models[k].id,
      unit: "score",
      value: calibration[k].brier,
      evidence: "measured",
      source: `results.json: calibration.${k}.brier`,
    }),
  );
}

function arm(
  measurement: string,
  model: string,
  modelId: string,
  a: { accuracy: number; n: number; wilson: number[] },
  source: string,
): LedgerRow {
  return row({
    measurement,
    model,
    modelId,
    unit: "share",
    value: a.accuracy,
    valueText: `${pct(a.accuracy)} (${Math.round(a.accuracy * a.n)} of ${a.n})`,
    lo: a.wilson[0],
    hi: a.wilson[1],
    evidence: "measured",
    source: `results.json: ${source}`,
  });
}

rows.push(
  arm("Ablation, image", MODEL.haiku, models.haiku.id, ablation.vision.haiku, "ablation.vision.haiku"),
  arm("Ablation, image", MODEL.luna, models.luna.id, ablation.vision.luna, "ablation.vision.luna"),
  arm("Ablation, text", MODEL.haiku, models.haiku.id, ablation.text.haiku, "ablation.text.haiku"),
  arm("Ablation, text", MODEL.luna, models.luna.id, ablation.text.luna, "ablation.text.luna"),
  arm("Ablation, code (one model, not compared)", "Codex", "", ablation.code.codex, "ablation.code.codex"),
);

for (const k of ["haiku", "luna"] as const) {
  const p = phrasing[k];
  rows.push(
    row({
      measurement: "Phrasing gap, formal minus casual (n=30)",
      model: MODEL[k],
      modelId: models[k].id,
      unit: "points",
      value: p.gap * 100,
      valueText: `${(p.gap * 100).toFixed(1)} points (p = ${p.p_value.toFixed(2)})`,
      lo: p.ci95[0] * 100,
      hi: p.ci95[1] * 100,
      evidence: "measured",
      source: `results.json: phrasing.${k}`,
    }),
  );
}

for (const k of ["haiku", "luna"] as const) {
  rows.push(
    row({
      measurement: "Parse failures in the search calls (counted as wrong)",
      model: MODEL[k],
      modelId: models[k].id,
      unit: "count",
      value: metrics[k].parse_fail,
      valueText: `${metrics[k].parse_fail} of ${results.fits[k].n + results.calibration[k].n} calls`,
      evidence: "measured",
      source: `results.json: metrics.${k}.parse_fail`,
      interval: "n/a",
    }),
  );
}

const v = validators;
rows.push(
  row({
    measurement: "Answer check: stored keys recomputed from the graph",
    model: "All",
    modelId: "",
    unit: "count",
    value: v.answerCheck.checked,
    valueText: `${v.answerCheck.checked} checked, ${v.answerCheck.mismatches.length} mismatches`,
    evidence: "measured",
    source: "results.json: validators.answerCheck",
    interval: "n/a",
  }),
  row({
    measurement: "Rebuild hashes: scenes rebuilt from their seeds",
    model: "All",
    modelId: "",
    unit: "count",
    value: v.rebuild.n,
    valueText: `${v.rebuild.n} scenes, ${v.rebuild.ok ? "pass" : "fail"}`,
    evidence: "measured",
    source: "results.json: validators.rebuild",
    interval: "n/a",
  }),
  row({
    measurement: "Mutation test: deliberate bugs caught",
    model: "All",
    modelId: "",
    unit: "count",
    value: v.mutation.killed,
    valueText: `${v.mutation.killed} of ${v.mutation.total}`,
    evidence: "measured",
    source: "results.json: validators.mutation",
    interval: "n/a",
  }),
);
for (const k of ["haiku", "luna"] as const) {
  const b = v.blindBaseline[k];
  rows.push(
    row({
      measurement: "Blind baseline: answers without the image (not flagged)",
      model: MODEL[k],
      modelId: models[k].id,
      unit: "count",
      value: Math.round(b.accuracy * b.n),
      valueText: `${Math.round(b.accuracy * b.n)} of ${b.n} correct`,
      evidence: "measured",
      source: `results.json: validators.blindBaseline.${k}`,
      interval: "n/a",
    }),
  );
}

rows.push(
  row({
    measurement: "Tier threshold, Easy: predicted accuracy",
    model: "Reference",
    modelId: "",
    unit: "share",
    value: tiers.easyMin,
    valueText: `${pct(tiers.easyMin)} or higher`,
    evidence: "predicted",
    source: "results.json: tiers.easyMin",
    interval: "n/a",
  }),
  row({
    measurement: "Tier threshold, Frontier: predicted accuracy",
    model: "Reference",
    modelId: "",
    unit: "share",
    value: null,
    valueText: `${pct(tiers.frontierLow)} to ${pct(tiers.frontierHigh)}`,
    evidence: "predicted",
    source: "results.json: tiers.frontierLow, tiers.frontierHigh",
    interval: "n/a",
  }),
  row({
    measurement: "Tier threshold, Beyond: predicted accuracy",
    model: "Reference",
    modelId: "",
    unit: "share",
    value: tiers.beyondMax,
    valueText: `${pct(tiers.beyondMax)} or lower`,
    evidence: "predicted",
    source: "results.json: tiers.beyondMax",
    interval: "n/a",
  }),
);

export const ledger: LedgerRow[] = rows;

export const meta = {
  commit: manifest.git_commit,
  configSha256: manifest.config_sha256,
  seed: manifest.global_seed,
  python: manifest.python,
  haikuModel: models.haiku.id,
  lunaModel: models.luna.id,
};

export const citation = `Pointbreak benchmark results. Version (git commit): ${manifest.git_commit}. Config sha256: ${manifest.config_sha256}. Global seed: ${manifest.global_seed}. Models: ${models.haiku.id} and ${models.luna.id}. Source: results.json.`;
