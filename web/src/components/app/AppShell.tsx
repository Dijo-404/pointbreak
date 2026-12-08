"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { AccountMenu } from "@/components/app/AccountMenu";
import { Button, Logo } from "@/components/ui";
import { NavLinks, PaletteKey, useScrolled } from "@/components/site/NavLinks";
import { navItems } from "@/components/site/navItems";

const focus = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink";

export function AppShell({ email, children }: { email: string; children: ReactNode }) {
  const scrolled = useScrolled();
  return (
    <div className="flex min-h-full flex-1 flex-col">
      <header
        className={`sticky top-0 z-20 border-b transition-[background-color,border-color] duration-300 ${
          scrolled ? "border-line bg-paper/70 backdrop-blur-md" : "border-transparent"
        }`}
      >
        <div className="mx-auto grid max-w-6xl grid-cols-[1fr_auto] items-center gap-x-4 gap-y-3 px-4 py-3 sm:px-6 md:grid-cols-[1fr_auto_1fr]">
          <Link
            href="/"
            aria-label="Pointbreak home"
            className={`inline-flex h-10 items-center justify-self-start rounded-full border border-line px-3.5 text-[15px] transition-colors hover:bg-ink hover:text-paper ${focus}`}
          >
            <Logo />
          </Link>
          <div className="col-span-2 row-start-2 flex min-w-0 overflow-x-auto md:col-span-1 md:col-start-2 md:row-start-auto md:justify-center">
            <NavLinks items={navItems(true)} />
          </div>
          <div className="relative flex items-center justify-self-end gap-2">
            <PaletteKey />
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
        </div>
      </header>
      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-6xl flex-1 px-4 py-12 outline-none sm:px-6 sm:py-16">{children}</main>
    </div>
  );
}
