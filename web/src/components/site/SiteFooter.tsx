import Link from "next/link";

const columns = [
  {
    title: "Site",
    links: [
      { href: "/results", label: "Results" },
      { href: "/benchmark", label: "Benchmark" },
      { href: "/docs", label: "Docs" },
    ],
  },
  {
    title: "Run",
    links: [
      { href: "/signup", label: "Run your model" },
      { href: "/login", label: "Sign in" },
      { href: "/app", label: "Your runs" },
    ],
  },
  {
    title: "Source",
    links: [{ href: "https://github.com/Dijo-404/pointbreak", label: "Code on GitHub" }],
  },
];

export function SiteFooter() {
  return (
    <footer className="no-print mt-24 border-t border-line">
      <div className="mx-auto max-w-6xl px-4 py-12">
        <div className="grid gap-10 md:grid-cols-[minmax(0,1fr)_auto]">
          <div className="space-y-3">
            <p className="font-display text-2xl tracking-tight">Pointbreak</p>
            <p className="max-w-md text-sm text-mute">
              A benchmark that finds where vision models stop reading pipe networks correctly. Answers come from graph
              reachability in code.
            </p>
          </div>
          <nav aria-label="Footer" className="grid grid-cols-2 gap-x-12 gap-y-8 sm:grid-cols-3">
            {columns.map((c) => (
              <div key={c.title} className="space-y-3">
                <p className="eyebrow">{c.title}</p>
                <ul className="space-y-2 text-sm">
                  {c.links.map((l) => (
                    <li key={l.href}>
                      <Link href={l.href} className="text-mute transition hover:text-ink focus-visible:outline-2 focus-visible:outline-accent">
                        {l.label}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </nav>
        </div>
        <div className="mt-10 border-t border-line pt-5">
          <p className="eyebrow leading-relaxed normal-case tracking-normal">
            Limits: parse failures count as wrong, the benchmark has one task family and two models, and scenes above 48
            pipes are not stable against earlier generator versions. Pointbreak intervals overlap, and the crossing and
            degradation coefficients include zero.
          </p>
        </div>
      </div>
    </footer>
  );
}
