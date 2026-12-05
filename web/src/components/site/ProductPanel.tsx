import { Fig, Frame, cx } from "@/components/ui";
import { IntervalChart } from "@/components/charts/IntervalChart";

const tiers = [
  { label: "Easy", value: 0.91, lo: 0.82, hi: 0.97, color: "var(--good)" },
  { label: "Frontier", value: 0.52, lo: 0.38, hi: 0.66, color: "var(--warn)" },
  { label: "Beyond", value: 0.18, lo: 0.08, hi: 0.31, color: "var(--bad)" },
];

const twins = [
  { label: "Both right", n: 9, tone: "bg-good" },
  { label: "Main only", n: 4, tone: "bg-warn" },
  { label: "Twin only", n: 3, tone: "bg-luna" },
  { label: "Both wrong", n: 4, tone: "bg-bad" },
];

const pct = (v: number) => `${Math.round(v * 100)}%`;

export function ProductPanel() {
  const total = twins.reduce((s, t) => s + t.n, 0);
  return (
    <Frame className="space-y-6 sm:p-6">
      <div className="flex items-start justify-between gap-4">
        <div className="space-y-1">
          <p className="eyebrow">Your run · tier accuracy</p>
          <p className="text-sm text-mute">Each bar is a tier. The band is a 95% interval.</p>
        </div>
        <span className="eyebrow shrink-0 rounded-sm border border-warn px-2 py-1 text-warn">
          Illustrative example
        </span>
      </div>

      <IntervalChart
        rows={tiers.map((t) => ({
          label: t.label,
          value: t.value,
          lo: t.lo,
          hi: t.hi,
          color: t.color,
          text: `${pct(t.value)} (${pct(t.lo)} to ${pct(t.hi)})`,
        }))}
        min={0}
        max={1}
        ticks={[0, 0.25, 0.5, 0.75, 1].map((v) => ({ value: v, label: pct(v) }))}
        bars
      />

      <div className="space-y-2 border-t border-line pt-5">
        <p className="eyebrow">Twin consistency · {total} pairs</p>
        <div className="flex h-3 overflow-hidden rounded-sm border border-line" role="img" aria-label="Twin pairs: 9 both right, 4 main only, 3 twin only, 4 both wrong. Illustrative.">
          {twins.map((t) => (
            <span key={t.label} className={cx("h-full", t.tone)} style={{ width: `${(t.n / total) * 100}%` }} />
          ))}
        </div>
        <dl className="tabnum grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-mute sm:grid-cols-4">
          {twins.map((t) => (
            <div key={t.label} className="flex justify-between gap-2">
              <dt>{t.label}</dt>
              <dd className="text-ink">{t.n}</dd>
            </div>
          ))}
        </dl>
      </div>

      <Fig n="3.1">Result panel, example numbers</Fig>
    </Frame>
  );
}
