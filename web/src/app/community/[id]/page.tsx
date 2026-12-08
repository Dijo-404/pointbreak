import Link from "next/link";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SiteHeader } from "@/components/site/SiteHeader";
import { RunResults } from "@/components/app/RunResults";
import { formatDate, scopeLabel } from "@/components/app/format";
import { getPublicRun } from "@/lib/community";
import { summarizeRun } from "@/lib/summary";
import { getUser } from "@/lib/supabase/server";

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const found = await getPublicRun((await params).id);
  return { title: found ? `${found.run.name} | Community | Pointbreak` : "Run not found | Pointbreak" };
}

export default async function CommunityRunPage({ params }: Props) {
  const [{ id }, signedIn] = await Promise.all([params, getUser().then(Boolean)]);
  const found = await getPublicRun(id);
  if (!found) notFound();
  const { run, rows } = found;

  return (
    <>
      <SiteHeader signedIn={signedIn} />
      <main id="main" tabIndex={-1} className="mx-auto w-full min-w-0 max-w-6xl space-y-8 px-4 py-10 outline-none">
        <header className="space-y-3">
          <Link href="/community" className="text-sm text-mute underline decoration-line-strong underline-offset-4 hover:text-ink">
            All community runs
          </Link>
          <h1 className="wrap-anywhere font-display text-3xl tracking-tight sm:text-4xl">{run.name}</h1>
          <p className="text-sm text-mute">
            <span className="wrap-anywhere font-mono">{run.model_id}</span>, {scopeLabel(run.scope)}, finished{" "}
            {run.finished_at ? formatDate(run.finished_at) : "—"}. Published by its owner. Model replies stay private.
          </p>
        </header>
        <RunResults rows={rows} summary={summarizeRun(run, rows)} shared />
      </main>
      <SiteFooter />
    </>
  );
}
