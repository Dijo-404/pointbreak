import Link from "next/link";
import { ButtonLink } from "@/components/ui";
import { ThemeToggle } from "@/components/ui/ThemeToggle";

const links = [
  { href: "/results", label: "Results" },
  { href: "/benchmark", label: "Benchmark" },
  { href: "/docs", label: "Docs" },
];

export function SiteHeader({ signedIn }: { signedIn: boolean }) {
  return (
    <header className="no-print sticky top-0 z-40 border-b border-line bg-paper/80 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-2.5">
        <Link href="/" className="font-display text-lg tracking-tight focus-visible:outline-2 focus-visible:outline-accent">
          Pointbreak
        </Link>
        <nav aria-label="Main" className="order-3 flex w-full items-center gap-5 text-sm md:order-none md:w-auto md:flex-1 md:justify-center">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className="text-mute transition hover:text-ink focus-visible:outline-2 focus-visible:outline-accent"
            >
              {l.label}
            </Link>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-2">
          <span className="eyebrow hidden items-center gap-1.5 rounded-full border border-line px-2.5 py-1 xl:inline-flex">
            <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-good" />
            benchmark v1
          </span>
          <ThemeToggle />
          {signedIn ? (
            <ButtonLink href="/app" className="px-3 py-1.5">
              Open app
            </ButtonLink>
          ) : (
            <>
              <span className="hidden sm:block">
                <ButtonLink href="/login" variant="secondary" className="px-3 py-1.5">
                  Sign in
                </ButtonLink>
              </span>
              <ButtonLink href="/signup" className="px-3 py-1.5">
                Run your model
              </ButtonLink>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
