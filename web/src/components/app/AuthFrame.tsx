import Link from "next/link";
import type { ReactNode } from "react";
import { Card, Fig } from "@/components/ui";

const focus = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent";

const specs: Array<[string, string]> = [
  ["Quick run", "12 tasks, a few minutes"],
  ["Full run", "all 80 tasks, including 20 Frontier twins"],
  ["Task review", "each image, answer and reply, one at a time"],
  ["Research report", "Markdown, HTML, or print to PDF"],
  ["Keys", "encrypted at rest, never shown again"],
];

export function AuthFrame({ title, footer, children }: { title: string; footer: ReactNode; children: ReactNode }) {
  return (
    <div className="flex flex-1 items-center px-4 py-12 sm:px-6 lg:py-20">
      <div className="mx-auto grid w-full max-w-5xl items-center gap-12 lg:grid-cols-2 lg:gap-16">
        <div className="isolate relative hidden lg:block">
          <section className="frame relative p-10">
            <div aria-hidden="true" className="grid-bg pointer-events-none absolute inset-0 opacity-70" />
            <div aria-hidden="true" className="glow pointer-events-none absolute inset-x-0 top-0 h-56" />
            <div className="relative">
            <Link href="/" className={`font-display text-2xl ${focus}`}>
              Pointbreak
            </Link>
            <p className="font-display mt-14 text-4xl leading-[1.1] tracking-tight">
              <span className="text-ink">Ask a model the same pipe-network questions.</span>{" "}
              <span className="text-mute">Score every answer, keep every reply, and check the numbers yourself.</span>
            </p>
            <div className="mt-14">
              <Fig n="0.1">What you get</Fig>
            </div>
            <ul className="mt-3 divide-y divide-line border-y border-line text-sm">
              {specs.map(([name, detail]) => (
                <li key={name} className="grid grid-cols-[8.5rem_1fr] gap-4 py-3">
                  <span className="font-mono text-xs uppercase tracking-wider text-ink">{name}</span>
                  <span className="text-mute">{detail}</span>
                </li>
              ))}
            </ul>
            </div>
          </section>
        </div>

        <div className="w-full max-w-md justify-self-center lg:justify-self-end">
          <Link href="/" className={`font-display mb-8 block text-2xl lg:hidden ${focus}`}>
            Pointbreak
          </Link>
          <Card className="p-6 sm:p-8">
            <h1 className="font-display text-3xl">{title}</h1>
            <div className="mt-6">{children}</div>
          </Card>
          <p className="mt-6 text-sm text-mute">{footer}</p>
        </div>
      </div>
    </div>
  );
}
