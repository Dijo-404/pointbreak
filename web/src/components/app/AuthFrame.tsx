import Link from "next/link";
import type { ReactNode } from "react";

export function AuthFrame({ title, footer, children }: { title: string; footer: ReactNode; children: ReactNode }) {
  return (
    <div className="flex flex-1 items-center justify-center px-4 py-16">
      <div className="w-full max-w-sm">
        <Link
          href="/"
          className="font-display mb-10 block text-2xl focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
        >
          Pointbreak
        </Link>
        <h1 className="font-display mb-6 text-3xl">{title}</h1>
        {children}
        <p className="mt-6 text-sm text-mute">{footer}</p>
      </div>
    </div>
  );
}
