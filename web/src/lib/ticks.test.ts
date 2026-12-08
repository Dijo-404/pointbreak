import { describe, expect, it } from "vitest";
import { ticksBetween } from "./ticks";

describe("ticksBetween", () => {
  it("steps from min to max inclusive without float drift", () => {
    expect(ticksBetween(-0.02, 0.04, 0.02)).toEqual([-0.02, 0, 0.02, 0.04]);
  });

  it("returns a single tick when min equals max", () => {
    expect(ticksBetween(0.5, 0.5, 0.1)).toEqual([0.5]);
  });
});
