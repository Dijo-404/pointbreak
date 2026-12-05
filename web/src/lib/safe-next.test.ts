import { describe, expect, it } from "vitest";
import { safeNext } from "./safe-next";

describe("safeNext", () => {
  it("keeps same-origin paths", () => {
    expect(safeNext("/app/keys")).toBe("/app/keys");
    expect(safeNext("/app/runs/1?tab=a#x")).toBe("/app/runs/1?tab=a#x");
  });

  it.each(["//evil.com", "/\\evil.com", "/\\/evil.com", "https://evil.com", "evil.com", "/app\n", "/ap p", "/a\\b", "", null, undefined, 5])(
    "rejects %s",
    (value) => {
      expect(safeNext(value)).toBe("/app");
    },
  );
});
