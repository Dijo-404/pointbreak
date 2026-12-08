import { describe, expect, it } from "vitest";
import { resultsCsv } from "@/lib/csv";
import type { RunResult } from "@/lib/types";

const row = (over: Partial<RunResult>): RunResult => ({
  run_id: "r",
  task_id: "t1",
  tier: "easy",
  twin_of: null,
  correct: true,
  parse_fail: false,
  parsed: ["F1", "F2"],
  response: "secret",
  prompt_tokens: 10,
  completion_tokens: 5,
  cost_usd: 0.001,
  latency_ms: 800,
  error: null,
  created_at: "",
  ...over,
});

describe("resultsCsv", () => {
  it("writes the header and one line per row without the response", () => {
    const lines = resultsCsv([row({}), row({ task_id: "t2", twin_of: "t1", correct: false, parsed: null, cost_usd: null })]).trimEnd().split("\n");
    expect(lines).toEqual([
      "task_id,tier,twin_of,correct,parse_fail,parsed,cost_usd,latency_ms,prompt_tokens,completion_tokens",
      "t1,easy,,true,false,F1 F2,0.001,800,10,5",
      "t2,easy,t1,false,false,,,800,10,5",
    ]);
    expect(lines.join("")).not.toContain("secret");
  });

  it("quotes fields with commas, quotes and newlines", () => {
    const csv = resultsCsv([row({ task_id: 'a,"b"\nc' })]);
    expect(csv).toContain('"a,""b""\nc",easy');
  });
});
