import "server-only";
import type { Command } from "@/components/site/CommandPalette";
import { allTasks } from "@/lib/bench";

const MODELS = "haiku luna model";

const RESULTS: Array<{ id: string; label: string; keywords?: string }> = [
  { id: "ledger", label: "Results ledger", keywords: MODELS },
  { id: "headline", label: "Headline pointbreaks", keywords: MODELS },
  { id: "coefficients", label: "Fitted coefficients", keywords: MODELS },
  { id: "comparison", label: "Model comparison", keywords: "gemini gemma llama qwen holdout brier cost" },
  { id: "forms", label: "Model forms", keywords: "additive interaction spline brier" },
  { id: "envelope", label: "Reliability envelope", keywords: "automate review escalate frontier 50 90" },
  { id: "sweeps", label: "Dial sweeps", keywords: "crossing degradation slope" },
  { id: "pilot", label: "Pilot" },
  { id: "ablation", label: "Ablation", keywords: MODELS },
  { id: "attribution", label: "Failure attribution", keywords: MODELS },
  { id: "phrasing", label: "Phrasing test" },
  { id: "validators", label: "Validators" },
  { id: "calibration", label: "Calibration" },
  { id: "provenance", label: "Provenance" },
  { id: "limitations", label: "Limitations" },
];

const DOCS = [
  { id: "what", label: "What a pointbreak is" },
  { id: "dials", label: "The three dials" },
  { id: "answers", label: "How answers are computed" },
  { id: "scoring", label: "Scoring" },
  { id: "tiers", label: "Tiers and twins" },
  { id: "evidence", label: "Reading the evidence labels" },
  { id: "cite", label: "How to cite the benchmark" },
  { id: "run", label: "How to run your model" },
  { id: "report", label: "How the report is built" },
  { id: "keys", label: "How API keys are handled" },
  { id: "limits", label: "Limitations" },
  { id: "offline", label: "Reproduce offline" },
  { id: "versions", label: "Benchmark versions" },
  { id: "extra", label: "Leak and pressure questions" },
  { id: "circuit", label: "Circuit family" },
  { id: "envelope", label: "Reliability envelope" },
  { id: "forms", label: "Model forms" },
  { id: "mcp", label: "MCP server" },
  { id: "handcheck", label: "Hand check protocol" },
];

const TIER = { easy: "Easy", frontier: "Frontier", beyond: "Beyond" } as const;

export function buildCommands(signedIn: boolean): Command[] {
  const account: Command[] = signedIn
    ? [
        { id: "runs", group: "Go to", label: "Your runs", href: "/app", keywords: "app dashboard" },
        { id: "keys", group: "Go to", label: "Keys", href: "/app/keys", keywords: "api key" },
        { id: "new-run", group: "Go to", label: "New run", href: "/app/runs/new", keywords: "evaluate start" },
      ]
    : [
        { id: "sign-in", group: "Go to", label: "Sign in", href: "/login" },
        { id: "sign-up", group: "Go to", label: "Create account", href: "/signup", keywords: "sign up register" },
      ];

  const tasks: Command[] = allTasks()
    .filter((t) => t.twinOf === null)
    .map((t) => ({
      id: `task-${t.id}`,
      group: "Tasks",
      label: `Task ${t.id}`,
      hint: `${TIER[t.tier]}, ${t.params.n_pipes} pipes`,
      href: `/benchmark?task=${t.id}`,
      keywords: TIER[t.tier].toLowerCase(),
    }));

  return [
    { id: "home", group: "Go to", label: "Home", href: "/" },
    { id: "results", group: "Go to", label: "Results", href: "/results", keywords: "haiku luna models pointbreak" },
    { id: "benchmark", group: "Go to", label: "Benchmark", href: "/benchmark" },
    { id: "handcheck", group: "Go to", label: "Hand check", href: "/handcheck", keywords: "trace audit blind key" },
    { id: "leaderboard", group: "Go to", label: "Leaderboard", href: "/leaderboard", keywords: "ranking public runs" },
    { id: "community", group: "Go to", label: "Community runs", href: "/community", keywords: "public published user runs results" },
    { id: "docs", group: "Go to", label: "Docs", href: "/docs" },
    ...account,
    ...RESULTS.map((s) => ({ id: `results-${s.id}`, group: "Results", label: s.label, href: `/results#${s.id}`, keywords: s.keywords })),
    ...DOCS.map((s) => ({ id: `docs-${s.id}`, group: "Docs", label: s.label, href: `/docs#${s.id}` })),
    ...tasks,
    { id: "github", group: "Links", label: "GitHub repository", href: "https://github.com/Dijo-404/pointbreak", keywords: "source code" },
  ];
}
