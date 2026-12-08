export type Tier = "easy" | "frontier" | "beyond";
export type ModelAlias = "haiku" | "luna";

export interface BenchTask {
  id: string;
  tier: Tier;
  twinOf: string | null;
  flip: string | null;
  question: string;
  answer: string[];
  params: { n_pipes: number; crossing_rate: number; degradation: number };
  pHat: Record<ModelAlias, number>;
  nFixtures: number;
  nValves: number;
  nOverpasses: number;
  image: string;
}

export type RunStatus = "queued" | "running" | "paused" | "done" | "failed" | "cancelled";
export type RunScope = "quick" | "full";

export interface Run {
  id: string;
  user_id: string;
  name: string;
  model_id: string;
  provider: string;
  api_key_id: string | null;
  scope: RunScope;
  status: RunStatus;
  max_usd: number;
  spent_usd: number;
  n_total: number;
  n_done: number;
  task_ids: string[];
  settings: { temperature: number; max_tokens: number; image_long_side: number; prompt_version: string };
  error: string | null;
  created_at: string;
  finished_at: string | null;
  public: boolean;
}

export interface RunResult {
  run_id: string;
  task_id: string;
  tier: Tier;
  twin_of: string | null;
  correct: boolean;
  parse_fail: boolean;
  parsed: string[] | null;
  response: string | null;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  cost_usd: number | null;
  latency_ms: number | null;
  finish_reason?: string | null;
  error: string | null;
  created_at: string;
}

export interface ApiKeyRow {
  id: string;
  label: string;
  provider: string;
  last4: string;
  created_at: string;
}

export interface ReportRow {
  id: string;
  run_id: string;
  title: string;
  markdown: string;
  share_token: string | null;
  created_at: string;
}

export interface Interval {
  p: number;
  lo: number;
  hi: number;
  k: number;
  n: number;
}

export interface TierSummary {
  tier: Tier;
  n: number;
  correct: number;
  acc: Interval;
  refHaiku: number;
  refLuna: number;
  parseFails: number;
}

export interface TwinSummary {
  pairs: number;
  bothRight: number;
  bothWrong: number;
  mainOnly: number;
  twinOnly: number;
  mcnemarP: number;
}

export interface RunSummary {
  n: number;
  correct: number;
  overall: Interval;
  tiers: TierSummary[];
  twins: TwinSummary | null;
  parseFails: number;
  errors: number;
  costUsd: number;
  promptTokens: number;
  completionTokens: number;
  medianLatencyMs: number | null;
  tierOrderOk: boolean | null;
}

export interface ReviewRow extends RunResult {
  answer: string[];
  image: string;
  question: string;
  params: BenchTask["params"];
  pHat: BenchTask["pHat"];
  flip: string | null;
  nFixtures: number;
}

export interface StepResponse {
  done: Array<{ taskId: string; correct: boolean; parseFail: boolean; costUsd: number | null }>;
  failed: Array<{ taskId: string; error: string }>;
  run: Run;
}
