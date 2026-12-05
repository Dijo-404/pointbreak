import type { ReactNode } from "react";

export function ScrollBox({ children }: { children: ReactNode }) {
  return (
    <>
      <div data-lenis-prevent tabIndex={0} className="overflow-x-auto rounded-xl border border-line focus-visible:outline-2 focus-visible:outline-ink">
        {children}
      </div>
      <p className="mt-2 text-xs text-mute sm:hidden">Swipe sideways to see the rest.</p>
    </>
  );
}
