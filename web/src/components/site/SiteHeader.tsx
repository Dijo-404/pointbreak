import Link from "next/link";
import { ButtonLink } from "@/components/ui";

const links = [
  { href: "/results", label: "Results" },
  { href: "/benchmark", label: "Benchmark" },
  { href: "/docs", label: "Docs" },
];

export function SiteHeader({ signedIn }: { signedIn: boolean }) {
  return (
    <header className="no-print border-b border-line bg-paper">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-6 gap-y-3 px-4 py-3">
        <Link href="/" className="font-display text-xl">
          Pointbreak
        </Link>
        <nav aria-label="Main" className="flex items-center gap-5 text-sm">
          {links.map((l) => (
            <Link key={l.href} href={l.href} className="text-mute transition hover:text-ink">
              {l.label}
            </Link>
          ))}
        </nav>
        {signedIn ? (
          <ButtonLink href="/app" className="px-3 py-1.5">
            Open app
          </ButtonLink>
        ) : (
          <div className="flex items-center gap-2">
            <ButtonLink href="/login" variant="ghost" className="px-3 py-1.5">
              Sign in
            </ButtonLink>
            <ButtonLink href="/signup" className="px-3 py-1.5">
              Run your model
            </ButtonLink>
          </div>
        )}
      </div>
    </header>
  );
}
