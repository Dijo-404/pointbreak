import type { Tier } from "@/lib/types";

type Evidence = "measured" | "predicted" | "estimated";
export type Unit = "pipes" | "share" | "points" | "score" | "count";

export type LedgerRow = {
  measurement: string;
  model: string;
  modelId: string;
  unit: Unit;
  value: number | null;
  valueText: string;
  lo: number | null;
  hi: number | null;
  interval: string;
  evidence: Evidence;
  source: string;
};

export type PublicTask = {
  id: string;
  tier: Tier;
  questionType: string;
  hasTwin: boolean;
  pipes: number;
  crossing: number;
  degradation: number;
  valves: number;
  fixtures: number;
  overpasses: number;
  haiku: number;
  luna: number;
  image: string;
};
