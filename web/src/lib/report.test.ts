import { describe, expect, it } from "vitest";
import { buildReport } from "@/lib/report";
import { summarizeRun } from "@/lib/summary";
import type { ReviewRow, Run } from "@/lib/types";

const run = {
  id: "run-1",
  name: "<b>Trial</b>",
  model_id: "vendor/model-x",
  scope: "quick",
  status: "done",
  n_total: 2,
  n_done: 2,
  spent_usd: 0.02,
  max_usd: 2,
  created_at: "2026-02-01T10:00:00Z",
  finished_at: "2026-02-01T11:00:00Z",
  settings: { temperature: 0, max_tokens: 6000, image_long_side: 1024, prompt_version: "v1" },
} as unknown as Run;

const base = {
  run_id: "run-1",
  twin_of: null,
  parse_fail: false,
  response: null,
  prompt_tokens: 50,
  completion_tokens: 10,
  cost_usd: 0.01,
  latency_ms: 800,
  error: null,
  created_at: "2026-02-01T10:30:00Z",
  image: "/benchmark/x.png",
  question: "q",
  params: { n_pipes: 40, crossing_rate: 0, degradation: 0 },
  pHat: { haiku: 0.6, luna: 0.7 },
  flip: null,
  nFixtures: 2,
};

const rows: ReviewRow[] = [
  { ...base, task_id: "a", tier: "easy", correct: true, parsed: ["F1"], answer: ["F1"] },
  { ...base, task_id: "b", tier: "beyond", correct: false, parsed: ["F1"], answer: ["F1", "F2"] },
];

describe("buildReport", () => {
  const summary = summarizeRun(run, rows);
  const report = buildReport(run, rows, summary);

  it("has every section in the Markdown", () => {
    for (const heading of ["## Run", "## Summary", "## Method", "## Results", "## Limitations", "## Reproducibility"]) {
      expect(report.markdown).toContain(heading);
    }
    expect(report.markdown).toContain("Twin consistency");
    expect(report.markdown).toContain("Accuracy by pipe count");
    expect(report.markdown).toContain("95% Wilson interval");
  });

  it("states the reference figures are predictions with no ranking claim", () => {
    expect(report.markdown).toContain("predictions from the search fits");
    expect(report.markdown).toContain("no ranking claim");
  });

  it("is a self-contained printable HTML page with escaped text", () => {
    expect(report.html.startsWith("<!doctype html>")).toBe(true);
    expect(report.html).toContain("@media print");
    expect(report.html).not.toContain("<link");
    expect(report.html).not.toContain("src=");
    expect(report.html).toContain("&lt;b&gt;Trial&lt;/b&gt;");
    expect(report.html).not.toContain("<b>Trial</b>");
  });

  it("gives the title from the run name", () => {
    expect(report.title).toBe("Pointbreak run: <b>Trial</b>");
  });
});
