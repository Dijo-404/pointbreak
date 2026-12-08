import Link from "next/link";
import { Logo } from "@/components/ui";

const columns = [
  {
    title: "Site",
    links: [
      { href: "/results", label: "Results" },
      { href: "/benchmark", label: "Benchmark" },
      { href: "/leaderboard", label: "Leaderboard" },
      { href: "/community", label: "Community" },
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

const focus = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink";

export function SiteFooter() {
  return (
    <footer className="no-print mt-24 border-t border-line">
      <div className="mx-auto max-w-6xl px-4 py-12">
        <div className="grid gap-10 md:grid-cols-[minmax(0,1fr)_auto]">
          <div className="space-y-3">
            <Logo className="text-[15px]" />
            <p className="max-w-md text-sm leading-relaxed text-mute">
              A benchmark that finds where vision models stop reading pipe networks correctly. Answers come from graph
              reachability in code.
            </p>
          </div>
          <nav aria-label="Footer" className="grid grid-cols-2 gap-x-12 gap-y-8 sm:grid-cols-3">
            {columns.map((c) => (
              <div key={c.title} className="space-y-3">
                <p className="text-sm text-ink">{c.title}</p>
                <ul className="text-sm">
                  {c.links.map((l) => (
                    <li key={l.href}>
                      <Link href={l.href} className={`inline-flex min-h-10 items-center rounded-sm text-mute transition-colors hover:text-ink ${focus}`}>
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
          <p className="max-w-3xl text-xs leading-relaxed text-faint">
            Limits: parse failures count as wrong, only the pipe-network family has full results (circuit has a pilot
            only), and scenes above 48 pipes are not stable against earlier generator versions. Haiku&apos;s and
            Luna&apos;s clean and degraded pointbreak intervals overlap, and their crossing and degradation coefficients
            include zero.
          </p>
        </div>
      </div>
    </footer>
  );
}
