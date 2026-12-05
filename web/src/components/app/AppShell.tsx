import Link from "next/link";
import type { ReactNode } from "react";
import { Button } from "@/components/ui";

const navLinks = [
  { href: "/app", label: "Runs" },
  { href: "/app/keys", label: "Keys" },
  { href: "/results", label: "Results" },
  { href: "/docs", label: "Docs" },
];

const focus = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent";

export function AppShell({ email, children }: { email: string; children: ReactNode }) {
  return (
    <div className="flex min-h-full flex-1 flex-col">
      <header className="border-b border-line bg-card">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-6 gap-y-3 px-4 py-3 sm:px-6">
          <Link href="/" className={`font-display text-xl ${focus}`}>
            Pointbreak
          </Link>
          <nav aria-label="Main" className="flex items-center gap-5 text-sm">
            {navLinks.map((link) => (
              <Link key={link.href} href={link.href} className={`text-ink hover:text-accent ${focus}`}>
                {link.label}
              </Link>
            ))}
          </nav>
          <details className="relative">
            <summary
              className={`cursor-pointer list-none rounded-lg border border-line px-3 py-1.5 text-sm hover:bg-paper ${focus}`}
            >
              Account
            </summary>
            <div className="absolute right-0 z-10 mt-2 w-64 rounded-xl border border-line bg-card p-4 shadow-sm">
              <p className="text-xs uppercase tracking-wide text-mute">Signed in as</p>
              <p className="mt-1 truncate text-sm">{email}</p>
              <form action="/auth/signout" method="post" className="mt-4">
                <Button type="submit" variant="secondary" className="w-full">
                  Sign out
                </Button>
              </form>
            </div>
          </details>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-10 sm:px-6">{children}</main>
    </div>
  );
}
