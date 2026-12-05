import { describe, expect, it } from "vitest";
import { mcnemarExact, wilson } from "@/lib/eval/stats";

describe("wilson", () => {
  it("matches the hand value for 8 of 10", () => {
    const [lo, hi] = wilson(8, 10);
    expect(lo).toBeCloseTo(0.4902, 3);
    expect(hi).toBeCloseTo(0.9433, 3);
  });

  it("returns the full range with no data", () => {
    expect(wilson(0, 0)).toEqual([0, 1]);
  });

  it("stays inside [0, 1] at the extremes", () => {
    const [lo, hi] = wilson(0, 5);
    expect(lo).toBe(0);
    expect(hi).toBeCloseTo(0.4343, 3);
  });
});

describe("mcnemarExact", () => {
  it("gives the exact two-sided p for 0 against 5", () => {
    expect(mcnemarExact(0, 5)).toBeCloseTo(0.0625, 10);
  });

  it("gives the exact two-sided p for 1 against 9", () => {
    expect(mcnemarExact(1, 9)).toBeCloseTo(0.021484375, 10);
  });

  it("is 1 when there are no discordant pairs or the split is even", () => {
    expect(mcnemarExact(0, 0)).toBe(1);
    expect(mcnemarExact(3, 3)).toBe(1);
  });
});
