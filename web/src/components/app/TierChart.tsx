import { formatPct } from "@/components/app/format";
import type { Tier, TierSummary } from "@/lib/types";

const W = 640;
const H = 300;
const L = 56;
const R = 16;
const T = 16;
const B = 44;
const order: Tier[] = ["easy", "frontier", "beyond"];
const label: Record<Tier, string> = { easy: "Easy", frontier: "Frontier", beyond: "Beyond" };

const columnX = (index: number) => L + ((W - L - R) / 3) * (index + 0.5);
const rowY = (value: number) => T + (1 - value) * (H - T - B);

const GAP = 14;

function labelY(own: number, other: number) {
  const y = rowY(own) + 4;
  const otherY = rowY(other) + 4;
  const clash = Math.abs(y - otherY) < GAP;
  if (!clash) return y;
  const shift = (GAP - Math.abs(y - otherY)) / 2;
  return own >= other ? y - shift : y + shift;
}

export function TierChart({ tiers }: { tiers: TierSummary[] }) {
  return (
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-labelledby="tier-chart-title" className="h-auto w-full">
      <title id="tier-chart-title">Accuracy by tier with 95% intervals and predicted accuracy ticks</title>
      {[0, 0.25, 0.5, 0.75, 1].map((value) => (
        <g key={value}>
          <line x1={L} x2={W - R} y1={rowY(value)} y2={rowY(value)} style={{ stroke: "var(--line)" }} />
          <text x={L - 8} y={rowY(value) + 4} textAnchor="end" fontSize="12" style={{ fill: "var(--mute)" }}>
            {Math.round(value * 100)}%
          </text>
        </g>
      ))}
      {order.map((name, index) => {
        const item = tiers.find((tier) => tier.tier === name);
        const cx = columnX(index);
        if (!item || item.n === 0) {
          return (
            <text key={name} x={cx} y={rowY(0.5)} textAnchor="middle" fontSize="13" style={{ fill: "var(--mute)" }}>
              No finished tasks
            </text>
          );
        }
        return (
          <g key={name}>
            <line
              x1={cx}
              x2={cx}
              y1={rowY(item.acc.hi)}
              y2={rowY(item.acc.lo)}
              strokeWidth={4}
              strokeLinecap="round"
              style={{ stroke: "var(--yours)", opacity: 0.35 }}
            />
            <circle cx={cx} cy={rowY(item.acc.p)} r={7} style={{ fill: "var(--yours)" }}>
              <title>{`${label[name]}: ${formatPct(item.acc.p)} (${item.correct} of ${item.n})`}</title>
            </circle>
            <line
              x1={cx - 36}
              x2={cx + 36}
              y1={rowY(item.refHaiku)}
              y2={rowY(item.refHaiku)}
              strokeWidth={2}
              strokeDasharray="4 3"
              style={{ stroke: "var(--haiku)" }}
            />
            <text x={cx + 40} y={labelY(item.refHaiku, item.refLuna)} fontSize="11" style={{ fill: "var(--haiku)" }}>
              Haiku {formatPct(item.refHaiku)}
            </text>
            <line
              x1={cx - 36}
              x2={cx + 36}
              y1={rowY(item.refLuna)}
              y2={rowY(item.refLuna)}
              strokeWidth={2}
              strokeDasharray="4 3"
              style={{ stroke: "var(--luna)" }}
            />
            <text x={cx + 40} y={labelY(item.refLuna, item.refHaiku)} fontSize="11" style={{ fill: "var(--luna)" }}>
              Luna {formatPct(item.refLuna)}
            </text>
            <text x={cx} y={H - 16} textAnchor="middle" fontSize="13" style={{ fill: "var(--ink)" }}>
              {`${label[name]} (n=${item.n})`}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
