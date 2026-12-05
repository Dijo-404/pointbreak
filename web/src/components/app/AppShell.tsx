import Link from "next/link";
import type { ReactNode } from "react";
import { AccountMenu } from "@/components/app/AccountMenu";
import { Button, Logo } from "@/components/ui";

const navLinks = [
  { href: "/app", label: "Runs" },
  { href: "/app/keys", label: "Keys" },
  { href: "/results", label: "Results" },
  { href: "/docs", label: "Docs" },
];

const focus = "focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ink";

export function AppShell({ email, children }: { email: string; children: ReactNode }) {
  return (
    <div className="flex min-h-full flex-1 flex-col">
      <header className="sticky top-0 z-20 border-b border-line bg-paper/90 backdrop-blur">
        <div className="relative mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-6 gap-y-3 px-4 py-3 sm:px-6">
          <Link href="/" aria-label="Pointbreak home" className={`-my-1.5 py-1.5 text-[15px] ${focus}`}>
            <Logo />
          </Link>
          <nav
            aria-label="Main"
            className="order-last flex w-full items-center gap-5 text-sm sm:order-none sm:ml-2 sm:mr-auto sm:w-auto"
          >
            {navLinks.map((link) => (
              <Link key={link.href} href={link.href} className={`-my-2.5 py-2.5 text-mute hover:text-ink ${focus}`}>
                {link.label}
              </Link>
            ))}
          </nav>
          <AccountMenu>
            <summary
              className={`inline-flex min-h-10 cursor-pointer list-none items-center rounded-lg border border-line px-3 text-sm text-mute hover:border-line-strong hover:text-ink ${focus}`}
            >
              Account
            </summary>
            <div className="absolute right-0 z-10 mt-2 w-64 rounded-xl border border-line bg-card p-4">
              <p className="text-xs text-faint">Signed in as</p>
              <p className="mt-1 truncate text-sm">{email}</p>
              <form action="/auth/signout" method="post" className="mt-4">
                <Button type="submit" variant="secondary" className="w-full">
                  Sign out
                </Button>
              </form>
            </div>
          </AccountMenu>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-12 sm:px-6 sm:py-16">{children}</main>
    </div>
  );
}
