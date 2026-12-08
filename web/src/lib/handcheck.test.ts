import { describe, expect, it } from "vitest";
import { answerCell, handSheet, readAnswer, scoreHand, summarySheet, verdict } from "@/lib/handcheck";

describe("readAnswer", () => {
  it("accepts a bare list, a full ANSWER line and NONE", () => {
    expect(readAnswer("f3, F1")).toEqual({ state: "ok", answer: ["F1", "F3"] });
    expect(readAnswer("ANSWER: F2")).toEqual({ state: "ok", answer: ["F2"] });
    expect(readAnswer("none")).toEqual({ state: "ok", answer: [] });
  });

  it("tells blank from unreadable", () => {
    expect(readAnswer("   ")).toEqual({ state: "blank" });
    expect(readAnswer("F1 F3")).toEqual({ state: "invalid" });
  });
});

describe("scoreHand", () => {
  const key = { a: ["F1", "F10"], b: [], c: ["F2"] };

  it("compares as sets and skips blank or unreadable answers", () => {
    const got = scoreHand({ a: "F10, F1", b: "NONE", c: "F3" }, key);
    expect(got.matches).toBe(2);
    expect(got.scored).toBe(3);
    expect(got.matchRate).toBeCloseTo(2 / 3);
    expect(verdict("F3", ["F2"])).toBe("mismatch");
  });

  it("returns a null rate and lists the unscored ids when nothing was answered", () => {
    const got = scoreHand({}, key);
    expect(got.scored).toBe(0);
    expect(got.matchRate).toBeNull();
    expect(got.unscored).toEqual(["a", "b", "c"]);
  });
});

describe("sheets", () => {
  it("writes the traced answer with an empty match until a key is given", () => {
    const md = handSheet([{ id: "a", tier: "easy" }], { a: "F1" }, null);
    expect(md).toContain("| task_id | tier | image | traced answer | match | notes |");
    expect(md).toContain("| a | easy | easy/a/image.png | ANSWER: F1 |  |  |");
  });

  it("fills answer and match once a key is given", () => {
    const md = handSheet([{ id: "a", tier: "easy" }], { a: "ANSWER: NONE" }, { a: [] });
    expect(answerCell("F2")).toBe("ANSWER: F2");
    expect(md).toContain("| a | easy | easy/a/image.png | ANSWER: NONE | yes |  |");
  });

  it("ticks only the matched summary boxes", () => {
    const md = summarySheet([{ class: "label_error", summary: "Text.", tasks: ["aa", "bb"] }], { aa: true });
    expect(md).toContain("## label_error\n\nText.\n\n- [x] task aa matches the image\n- [ ] task bb matches the image");
  });
});
