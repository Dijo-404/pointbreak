import { ScrollBox } from "./ScrollBox";

type Bin = { acc: number; mean_p: number; n: number; wilson: number[] };
type Series = { name: string; color: string; bins: Bin[] };

const W = 480;
const H = 360;
const L = 52;
const R = 16;
const T = 16;
const B = 40;
const ticks = [0, 0.25, 0.5, 0.75, 1];

const x = (v: number) => L + v * (W - L - R);
const y = (v: number) => H - B - v * (H - B - T);
const pct = (v: number) => `${Math.round(v * 100)}%`;

export function ReliabilityPlot({ series }: { series: Series[] }) {
  return (
    <figure className="max-w-2xl space-y-3">
      <ScrollBox>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Reliability diagram: predicted accuracy against observed accuracy for Haiku and Luna, with a diagonal for perfect calibration." className="h-auto min-w-[30rem] w-full bg-card">
          {ticks.map((t) => (
            <g key={t}>
              <line x1={x(t)} x2={x(t)} y1={T} y2={H - B} style={{ stroke: "var(--line)" }} />
              <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} style={{ stroke: "var(--line)" }} />
              <text x={x(t)} y={H - B + 16} textAnchor="middle" className="fill-mute text-[11px] tabnum">
                {pct(t)}
              </text>
              <text x={L - 8} y={y(t) + 4} textAnchor="end" className="fill-mute text-[11px] tabnum">
                {pct(t)}
              </text>
            </g>
          ))}
          <line x1={x(0)} y1={y(0)} x2={x(1)} y2={y(1)} strokeDasharray="4 4" style={{ stroke: "var(--mute)" }} />
          <text x={(L + W - R) / 2} y={H - 6} textAnchor="middle" className="fill-mute text-[11px]">
            Predicted accuracy
          </text>
          <text x={10} y={(T + H - B) / 2} textAnchor="middle" transform={`rotate(-90 10 ${(T + H - B) / 2})`} className="fill-mute text-[11px]">
            Observed accuracy
          </text>
          {series.map((s) =>
            s.bins.map((b) => (
              <g key={`${s.name}-${b.mean_p}`}>
                <line x1={x(b.mean_p)} x2={x(b.mean_p)} y1={y(b.wilson[0])} y2={y(b.wilson[1])} strokeWidth={1.5} style={{ stroke: s.color }} />
                <circle cx={x(b.mean_p)} cy={y(b.acc)} r={3 + Math.sqrt(b.n) * 1.2} fillOpacity={0.85} style={{ fill: s.color }} />
              </g>
            )),
          )}
        </svg>
      </ScrollBox>
      <ul className="flex flex-wrap gap-x-5 gap-y-1 text-sm">
        {series.map((s) => (
          <li key={s.name} className="flex items-center gap-2">
            <span className="inline-block h-2.5 w-2.5 rounded-full" style={{ background: s.color }} aria-hidden="true" />
            {s.name}
          </li>
        ))}
      </ul>
    </figure>
  );
}
