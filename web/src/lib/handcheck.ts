import { parse } from "@/lib/eval/parse";

export type Key = Record<string, string[]>;
export type Read = { state: "blank" } | { state: "invalid" } | { state: "ok"; answer: string[] };
export type Verdict = "match" | "mismatch" | "unscored";

export const PROTOCOL =
  "Trace the plan by hand from the image alone. Do not open task.json, the key or the scene. First list which fixtures receive water. Then fill the traced answer. Finish with a final line in the form `ANSWER: F1, F3` or `ANSWER: NONE`.";

// shortcut: one typed line per task, so the ANSWER line is added when the reply omits it, upgrade if replies get longer
export function readAnswer(text: string): Read {
  const t = text.trim();
  if (!t) return { state: "blank" };
  const answer = parse(/^answer\s*:/i.test(t) ? t : `ANSWER: ${t}`);
  return answer === null ? { state: "invalid" } : { state: "ok", answer };
}

function sameFixtures(a: string[], b: string[]): boolean {
  const left = new Set(a);
  return left.size === new Set(b).size && b.every((x) => left.has(x));
}

export function verdict(text: string, want: string[]): Verdict {
  const read = readAnswer(text);
  if (read.state !== "ok") return "unscored";
  return sameFixtures(read.answer, want) ? "match" : "mismatch";
}

export function scoreHand(answers: Record<string, string>, key: Key) {
  const verdicts = Object.entries(key).map(([id, want]) => ({ id, verdict: verdict(answers[id] ?? "", want) }));
  const scored = verdicts.filter((v) => v.verdict !== "unscored").length;
  const matches = verdicts.filter((v) => v.verdict === "match").length;
  return {
    verdicts,
    scored,
    matches,
    matchRate: scored ? matches / scored : null,
    unscored: verdicts.filter((v) => v.verdict === "unscored").map((v) => v.id),
  };
}

export function answerCell(text: string): string {
  const read = readAnswer(text);
  if (read.state !== "ok") return "";
  return read.answer.length ? `ANSWER: ${read.answer.join(", ")}` : "ANSWER: NONE";
}

export function handSheet(
  rows: Array<{ id: string; tier: string }>,
  answers: Record<string, string>,
  key: Key | null,
  notes: Record<string, string> = {},
): string {
  const lines = [
    "# Hand check sheet",
    "",
    PROTOCOL,
    "",
    "| task_id | tier | image | traced answer | match | notes |",
    "| --- | --- | --- | --- | --- | --- |",
  ];
  for (const { id, tier } of rows) {
    const v = key ? verdict(answers[id] ?? "", key[id]) : "unscored";
    const match = v === "match" ? "yes" : v === "mismatch" ? "no" : "";
    lines.push(`| ${id} | ${tier} | ${tier}/${id}/image.png | ${answerCell(answers[id] ?? "")} | ${match} | ${notes[id] ?? ""} |`);
  }
  return `${lines.join("\n")}\n`;
}

export function summarySheet(
  sections: Array<{ class: string; summary: string; tasks: string[] }>,
  marks: Record<string, boolean>,
): string {
  const out = ["# Summary check", ""];
  for (const s of sections) {
    out.push(`## ${s.class}`, "", s.summary, "");
    for (const id of s.tasks) out.push(`- [${marks[id] ? "x" : " "}] task ${id} matches the image`);
    out.push("");
  }
  return out.join("\n");
}
