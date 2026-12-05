import { describe, expect, it } from "vitest";
import { summarizeRun } from "@/lib/summary";
import type { ReviewRow, Run } from "@/lib/types";

const run = { spent_usd: 0.5 } as Run;

function row(id: string, tier: ReviewRow["tier"], correct: boolean, twinOf: string | null = null, extra: Partial<ReviewRow> = {}): ReviewRow {
  return {
    run_id: "r",
    task_id: id,
    tier,
    twin_of: twinOf,
    correct,
    parse_fail: false,
    parsed: correct ? ["F1"] : ["F2"],
    response: null,
    prompt_tokens: 100,
    completion_tokens: 20,
    cost_usd: 0.01,
    latency_ms: 1000,
    error: null,
    created_at: "2026-01-01T00:00:00Z",
    answer: ["F1"],
    image: "/benchmark/x.png",
    question: "q",
    params: { n_pipes: 20, crossing_rate: 0, degradation: 0 },
    pHat: { haiku: 0.5, luna: 0.5 },
    flip: null,
    nFixtures: 1,
    ...extra,
  };
}

describe("summarizeRun", () => {
  const rows: ReviewRow[] = [
    row("e1", "easy", true),
    row("e2", "easy", true),
    row("e3", "easy", false, null, { parse_fail: true, parsed: null }),
    row("f1", "frontier", true),
    row("f2", "frontier", false),
    row("b1", "beyond", false),
    row("b2", "beyond", false),
    row("tw1", "frontier", true, "f1"),
    row("tw2", "frontier", false, "f2"),
  ];
  const s = summarizeRun(run, rows);

  it("counts accuracy over main tasks only", () => {
    expect(s.n).toBe(7);
    expect(s.correct).toBe(3);
    expect(s.overall.k).toBe(3);
    expect(s.overall.n).toBe(7);
  });

  it("gives per-tier counts and Wilson intervals", () => {
    const easy = s.tiers[0];
    expect(easy).toMatchObject({ tier: "easy", n: 3, correct: 2, parseFails: 1 });
    expect(easy.acc.p).toBeCloseTo(2 / 3, 6);
    expect(easy.acc.lo).toBeGreaterThan(0);
    expect(easy.acc.hi).toBeLessThan(1);
  });

  it("pairs twins with mains and runs an exact McNemar test", () => {
    expect(s.twins).toMatchObject({ pairs: 2, bothRight: 1, bothWrong: 1, mainOnly: 0, twinOnly: 0 });
    expect(s.twins?.mcnemarP).toBe(1);
  });

  it("reports parse fails, cost, tokens, median latency and tier order", () => {
    expect(s.parseFails).toBe(1);
    expect(s.errors).toBe(0);
    expect(s.costUsd).toBe(0.5);
    expect(s.promptTokens).toBe(900);
    expect(s.completionTokens).toBe(180);
    expect(s.medianLatencyMs).toBe(1000);
    expect(s.tierOrderOk).toBe(true);
  });

  it("returns null twins and tier order when there is nothing to compare", () => {
    const empty = summarizeRun(run, []);
    expect(empty.twins).toBeNull();
    expect(empty.tierOrderOk).toBeNull();
    expect(empty.medianLatencyMs).toBeNull();
  });
});
