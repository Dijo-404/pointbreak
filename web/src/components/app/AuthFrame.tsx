import Link from "next/link";
import type { ReactNode } from "react";
import { Card, Logo } from "@/components/ui";
import { Stagger } from "@/components/app/Enter";

const focus = "rounded-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink";

const specs: Array<[string, string]> = [
  ["Quick run", "12 tasks, a few minutes"],
  ["Full run", "all 80 tasks, including 20 Frontier twins"],
  ["Task review", "each image, answer and reply, one at a time"],
  ["Research report", "Markdown, HTML, or print to PDF"],
  ["Keys", "encrypted at rest, never shown again"],
];

export function AuthFrame({ title, footer, children }: { title: string; footer: ReactNode; children: ReactNode }) {
  return (
    <div className="flex flex-1 items-start px-4 py-12 sm:px-6 lg:py-20">
      <div className="mx-auto grid w-full max-w-5xl items-start gap-12 lg:grid-cols-2 lg:gap-20">
        <section className="hidden lg:block">
          <Link href="/" aria-label="Pointbreak home" className={`text-[15px] ${focus}`}>
            <Logo />
          </Link>
          <p className="font-display mt-14 text-4xl leading-[1.1]">
            <span className="text-ink">Ask a model the same pipe-network questions.</span>{" "}
            <span className="text-mute">Score every answer, keep every reply, and check the numbers yourself.</span>
          </p>
          <Stagger as="ul" className="mt-12 divide-y divide-line border-y border-line text-sm">
            {specs.map(([name, detail]) => (
              <li key={name} className="grid grid-cols-[8.5rem_1fr] gap-4 py-3">
                <span className="text-ink">{name}</span>
                <span className="text-mute">{detail}</span>
              </li>
            ))}
          </Stagger>
        </section>

        <div className="w-full max-w-md justify-self-center lg:justify-self-end">
          <Link href="/" aria-label="Pointbreak home" className={`mb-8 flex min-h-10 w-fit items-center text-[15px] lg:hidden ${focus}`}>
            <Logo />
          </Link>
          <Card className="p-6 sm:p-8">
            <h1 className="font-display text-2xl">{title}</h1>
            <div className="mt-6">{children}</div>
          </Card>
          <p className="mt-6 text-sm text-mute">{footer}</p>
        </div>
      </div>
    </div>
  );
}
