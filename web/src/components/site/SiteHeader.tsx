import Link from "next/link";
import { ButtonLink, Logo } from "@/components/ui";

const links = [
  { href: "/results", label: "Results" },
  { href: "/benchmark", label: "Benchmark" },
  { href: "/docs", label: "Docs" },
];

const focus = "focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ink";

export function SiteHeader({ signedIn }: { signedIn: boolean }) {
  return (
    <header className="no-print sticky top-0 z-40 border-b border-line bg-paper/80 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-8 gap-y-2 px-4 py-3">
        <Link href="/" aria-label="Pointbreak home" className={`inline-flex min-h-10 items-center text-[15px] ${focus}`}>
          <Logo />
        </Link>
        <nav aria-label="Main" className="order-3 flex w-full items-center gap-6 text-sm md:order-none md:w-auto md:flex-1">
          {links.map((l) => (
            <Link key={l.href} href={l.href} className={`inline-flex min-h-10 items-center text-mute transition-colors hover:text-ink ${focus}`}>
              {l.label}
            </Link>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-4">
          {signedIn ? (
            <ButtonLink href="/app" className="h-10">
              Open app
            </ButtonLink>
          ) : (
            <>
              <Link href="/login" className={`hidden text-sm text-mute transition-colors hover:text-ink sm:block ${focus}`}>
                Sign in
              </Link>
              <ButtonLink href="/signup" className="h-10">
                Run your model
              </ButtonLink>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
