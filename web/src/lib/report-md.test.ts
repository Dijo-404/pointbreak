import { describe, expect, it } from "vitest";
import { parseMarkdown } from "@/lib/report-md";

describe("parseMarkdown", () => {
  it("reads headings, lists and tables", () => {
    const md = "# T\n\nText\n\n- a\n- b\n\n| X | Y |\n| --- | --- |\n| 1 \\| 2 | 3 |\n";
    expect(parseMarkdown(md)).toEqual([
      { kind: "h", level: 1, text: "T" },
      { kind: "p", text: "Text" },
      { kind: "ul", items: ["a", "b"] },
      { kind: "table", head: ["X", "Y"], rows: [["1 | 2", "3"]] },
    ]);
  });

  it("keeps markup as plain text", () => {
    expect(parseMarkdown("<script>x</script>")).toEqual([{ kind: "p", text: "<script>x</script>" }]);
  });
});
