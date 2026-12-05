import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { RunRunner } from "@/components/app/RunRunner";
import { getRun } from "@/lib/runs";

export const metadata: Metadata = { title: "Run | Pointbreak" };

export default async function RunPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const run = await getRun(id);
  if (!run) notFound();

  return <RunRunner runId={id} />;
}
