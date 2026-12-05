"use client";

import Link from "next/link";
import { ButtonLink, Logo } from "@/components/ui";
import { NavLinks, PaletteKey, useScrolled } from "./NavLinks";
import { navItems } from "./navItems";

const focus = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink";

export function SiteHeader({ signedIn }: { signedIn: boolean }) {
  const scrolled = useScrolled();
  return (
    <header
      className={`no-print sticky top-0 z-40 border-b transition-[background-color,border-color] duration-300 ${
        scrolled ? "border-line bg-paper/70 backdrop-blur-md" : "border-transparent"
      }`}
    >
      <div className="mx-auto grid max-w-6xl grid-cols-[1fr_auto] items-center gap-x-4 gap-y-3 px-4 py-3 md:grid-cols-[1fr_auto_1fr]">
        <Link
          href="/"
          aria-label="Pointbreak home"
          className={`inline-flex h-10 items-center justify-self-start rounded-full border border-line px-3.5 text-[15px] transition-colors hover:bg-ink hover:text-paper ${focus}`}
        >
          <Logo />
        </Link>
        <div className="col-span-2 row-start-2 flex justify-center md:col-span-1 md:col-start-2 md:row-start-auto">
          <NavLinks items={navItems(signedIn)} />
        </div>
        <div className="flex items-center justify-self-end gap-2 sm:gap-4">
          <PaletteKey />
          {signedIn ? (
            <ButtonLink href="/app" className="h-10 shrink-0 whitespace-nowrap">
              Open app
            </ButtonLink>
          ) : (
            <>
              <Link
                href="/login"
                className={`hidden min-h-10 items-center whitespace-nowrap rounded-full px-2 text-sm text-mute transition-colors hover:text-ink sm:inline-flex md:hidden lg:inline-flex ${focus}`}
              >
                Sign in
              </Link>
              <ButtonLink href="/signup" className="h-10 shrink-0 whitespace-nowrap">
                Run your model
              </ButtonLink>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
