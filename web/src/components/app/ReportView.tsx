"use client";

import { useRef, useState } from "react";
import { Button, Fig, Notice } from "@/components/ui";
import { api, errorMessage } from "@/components/app/api";
import { linkButton } from "@/components/app/format";

export function ReportView({ runId, html }: { runId: string; html: string }) {
  const frameRef = useRef<HTMLIFrameElement>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function save() {
    if (saving || saved) return;
    setSaving(true);
    setError(null);
    try {
      const report = await api<{ id: string; title: string }>(`/api/runs/${runId}/report`, { method: "POST" });
      setSaved(report.title);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <div className="flex flex-wrap gap-3">
        <a href={`/api/runs/${runId}/report?format=md`} download className={linkButton}>
          Download Markdown
        </a>
        <a href={`/api/runs/${runId}/report?format=html`} download className={linkButton}>
          Download HTML
        </a>
        <Button variant="secondary" onClick={() => frameRef.current?.contentWindow?.print()}>
          Print / Save as PDF
        </Button>
        <Button onClick={save} aria-disabled={saving || saved !== null || undefined} className="aria-disabled:opacity-50">
          {saving ? "Saving..." : saved ? "Saved" : "Save to my reports"}
        </Button>
      </div>

      <div role="status" className="empty:hidden">
        {saved ? <Notice tone="good">Saved “{saved}” to your reports.</Notice> : null}
      </div>
      {error ? <Notice tone="bad">{error}</Notice> : null}

      <section className="frame space-y-4 p-4 sm:p-5">
        <Fig>Report preview (always light for printing)</Fig>
        <iframe
          ref={frameRef}
          title="Report preview"
          tabIndex={-1}
          srcDoc={html}
          sandbox="allow-same-origin allow-modals"
          className="min-h-[75vh] w-full rounded-md border border-line bg-white"
        />
      </section>
    </>
  );
}
