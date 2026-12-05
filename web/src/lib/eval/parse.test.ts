import { describe, expect, it } from "vitest";
import golden from "@/lib/eval/golden.json";
import { parse, score } from "@/lib/eval/parse";

describe("parse", () => {
  it.each(golden)("matches the Python parser for $text", ({ text, parsed }) => {
    expect(parse(text)).toEqual(parsed);
  });

  it("takes the last ANSWER line and treats NONE as an empty set", () => {
    expect(parse("ANSWER: F1\nANSWER: NONE")).toEqual([]);
  });

  it("returns null when there is no answer line", () => {
    expect(parse("I think F1")).toBeNull();
  });
});

describe("score", () => {
  it("is exact on set equality and gives Jaccard overlap", () => {
    expect(score(["F1", "F3"], ["F3", "F1"])).toEqual({ exact: true, jaccard: 1 });
    expect(score(["F1", "F2"], ["F2", "F3"])).toEqual({ exact: false, jaccard: 1 / 3 });
  });

  it("scores a parse failure as wrong", () => {
    expect(score(null, ["F1"])).toEqual({ exact: false, jaccard: 0 });
  });

  it("treats two empty sets as a full match", () => {
    expect(score([], [])).toEqual({ exact: true, jaccard: 1 });
  });
});
