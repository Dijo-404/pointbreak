import { describe, expect, it } from "vitest";
import { allTasks, pickTasks, referenceFor } from "@/lib/bench";

describe("bench", () => {
  it("picks 4 main tasks per tier for quick, in tier order", () => {
    const quick = pickTasks("quick");
    expect(quick).toHaveLength(12);
    expect(quick.map((t) => t.tier)).toEqual([
      "easy", "easy", "easy", "easy",
      "frontier", "frontier", "frontier", "frontier",
      "beyond", "beyond", "beyond", "beyond",
    ]);
    expect(quick.every((t) => t.twinOf === null)).toBe(true);
  });

  it("picks all 80 tasks for full", () => {
    expect(allTasks()).toHaveLength(80);
    expect(pickTasks("full")).toHaveLength(80);
  });

  it("gives reference means in [0, 1] for each tier", () => {
    for (const tier of ["easy", "frontier", "beyond"] as const) {
      const ref = referenceFor(tier);
      for (const v of [ref.haiku, ref.luna]) {
        expect(v).toBeGreaterThanOrEqual(0);
        expect(v).toBeLessThanOrEqual(1);
      }
    }
  });
});
