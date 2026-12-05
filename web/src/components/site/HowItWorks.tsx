import { Fig } from "@/components/ui";

const steps = [
  {
    n: "1.1",
    title: "Generate",
    text: "A scene sampler builds a pipe network with valves, fixtures and overpasses. A crossing can look like a joint, so the picture is ambiguous on purpose.",
    art: (
      <svg viewBox="0 0 200 120" className="h-auto w-full text-mute" fill="none" stroke="currentColor" strokeWidth={1} strokeLinejoin="round" aria-hidden="true">
        <path d="M20 90 L60 70 L100 90 L140 70 L180 90" className="text-haiku" stroke="currentColor" />
        <path d="M60 70 V40 L100 20 L140 40 V70" className="text-haiku" stroke="currentColor" />
        <path d="M100 90 V60" className="text-haiku" stroke="currentColor" />
        <path d="M94 84 L100 90 L94 96 Z M106 84 L100 90 L106 96 Z" fill="currentColor" fillOpacity={0.15} />
        <circle cx="60" cy="40" r="4" />
        <circle cx="140" cy="40" r="4" />
        <circle cx="180" cy="90" r="4" />
        <circle cx="100" cy="60" r="4" />
        <path d="M128 22 L150 22" strokeDasharray="2 3" />
      </svg>
    ),
  },
  {
    n: "1.2",
    title: "Search",
    text: "Sobol points and a logistic fit find where each model drops to 50 percent along pipe count, crossing rate and image degradation.",
    art: (
      <svg viewBox="0 0 200 120" className="h-auto w-full text-mute" fill="none" stroke="currentColor" strokeWidth={1} aria-hidden="true">
        <path d="M20 16 V104 H184" />
        <path d="M20 50 H100 V104" strokeDasharray="3 4" />
        <path d="M20 88 C60 86 80 62 100 50 S140 22 184 20 L184 30 C140 34 120 62 100 62 S60 98 20 98 Z" fill="currentColor" fillOpacity={0.12} stroke="none" />
        <path d="M20 92 C60 90 80 56 100 50 S140 24 184 22" className="text-haiku" stroke="currentColor" />
        <circle cx="100" cy="50" r="3" fill="currentColor" />
      </svg>
    ),
  },
  {
    n: "1.3",
    title: "Score",
    text: "Tasks are binned by the reference model's predicted accuracy. Frontier tasks get a counterfactual twin that flips one valve.",
    art: (
      <svg viewBox="0 0 200 120" className="h-auto w-full text-mute" fill="none" stroke="currentColor" strokeWidth={1} strokeLinejoin="round" aria-hidden="true">
        <rect x="12" y="30" width="76" height="60" />
        <rect x="112" y="30" width="76" height="60" />
        <path d="M24 60 H76" className="text-haiku" stroke="currentColor" />
        <path d="M124 60 H176" className="text-haiku" stroke="currentColor" />
        <path d="M42 54 L50 60 L42 66 Z M58 54 L50 60 L58 66 Z" fill="currentColor" fillOpacity={0.15} />
        <path d="M144 46 L150 54 L156 46 Z M144 74 L150 66 L156 74 Z" fill="currentColor" fillOpacity={0.15} />
        <path d="M100 40 V80" strokeDasharray="2 3" />
      </svg>
    ),
  },
];

export function HowItWorks() {
  return (
    <section aria-labelledby="how" className="space-y-8">
      <div className="max-w-2xl space-y-3">
        <p className="eyebrow">How it works</p>
        <h2 id="how" className="font-display text-3xl tracking-tight sm:text-4xl">
          Generate, search, score.
        </h2>
      </div>
      <ol className="grid gap-5 md:grid-cols-3">
        {steps.map((s) => (
          <li key={s.title} className="space-y-3">
            <div className="frame rounded-sm p-4">{s.art}</div>
            <Fig n={s.n}>{s.title}</Fig>
            <p className="text-sm text-mute">{s.text}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
