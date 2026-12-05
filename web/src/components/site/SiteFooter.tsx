import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="no-print mt-16 border-t border-line">
      <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-8 text-sm text-mute">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="font-display text-base text-ink">Pointbreak</p>
          <nav aria-label="Footer" className="flex gap-5">
            <Link href="/results" className="hover:text-ink">Results</Link>
            <Link href="/benchmark" className="hover:text-ink">Benchmark</Link>
            <Link href="/docs" className="hover:text-ink">Docs</Link>
            <a href="https://github.com/Dijo-404/pointbreak" className="hover:text-ink">Code</a>
          </nav>
        </div>
        <p>
          Limits: parse failures count as wrong, the benchmark has one task family and two models, and scenes above 48
          pipes are not stable against earlier generator versions.
        </p>
      </div>
    </footer>
  );
}
