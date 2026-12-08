import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ButtonLink, Notice, PageHeader } from "@/components/ui";
import { ReportView } from "@/components/app/ReportView";
import { getReviewRows, getRun } from "@/lib/runs";
import { createClient } from "@/lib/supabase/server";
import { buildReport } from "@/lib/report";
import { summarizeRun } from "@/lib/summary";

export const metadata: Metadata = { title: "Report | Pointbreak" };

export default async function ReportPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const run = await getRun(id);
  if (!run) notFound();

  const rows = await getReviewRows(id);
  const summary = summarizeRun(run, rows);
  const report = buildReport(run, rows, summary);
  const { data: saved } = await (await createClient())
    .from("reports")
    .select("id, share_token")
    .eq("run_id", id)
    .limit(1)
    .maybeSingle();

  return (
    <>
      <PageHeader
        title={report.title}
        lead="Generated from the results so far. Any model-written text in the report is labelled as such."
        actions={
          <ButtonLink href={`/app/runs/${id}`} variant="secondary">
            Back to run
          </ButtonLink>
        }
      />
      <div className="space-y-6">
        {rows.length === 0 ? <Notice>No tasks have finished yet, so the report has no results.</Notice> : null}
        <ReportView runId={id} html={report.html} report={saved} />
      </div>
    </>
  );
}
