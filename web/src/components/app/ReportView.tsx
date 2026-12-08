"use client";

import { useRef, useState, useSyncExternalStore } from "react";
import { Button, Fig, Input, Notice } from "@/components/ui";
import { api, errorMessage } from "@/components/app/api";
import { linkButton } from "@/components/app/format";

const noop = () => () => {};

export function ReportView({
  runId,
  html,
  report,
}: {
  runId: string;
  html: string;
  report: { id: string; share_token: string | null } | null;
}) {
  const frameRef = useRef<HTMLIFrameElement>(null);
  const origin = useSyncExternalStore(noop, () => window.location.origin, () => "");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState<string | null>(null);
  const [reportId, setReportId] = useState(report?.id ?? null);
  const [token, setToken] = useState(report?.share_token ?? null);
  const [sharing, setSharing] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function persist() {
    const res = await api<{ id: string; title: string }>(`/api/runs/${runId}/report`, { method: "POST" });
    setReportId(res.id);
    setSaved(res.title);
    return res.id;
  }

  async function run(set: (busy: boolean) => void, task: () => Promise<void>) {
    set(true);
    setError(null);
    try {
      await task();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      set(false);
    }
  }

  const save = () => (saving || saved ? undefined : run(setSaving, async () => void (await persist())));

  const share = () =>
    sharing
      ? undefined
      : run(setSharing, async () => {
          const id = await persist();
          const res = await api<{ token: string }>(`/api/reports/${id}/share`, { method: "POST" });
          setToken(res.token);
          setCopied(false);
        });

  const revoke = () =>
    sharing || !reportId
      ? undefined
      : run(setSharing, async () => {
          await api(`/api/reports/${reportId}/share`, { method: "DELETE" });
          setToken(null);
        });

  const link = token ? `${origin}/r/${token}` : "";
  async function copy() {
    try {
      await navigator.clipboard.writeText(link);
      setCopied(true);
    } catch {
      setError("Copy failed: select the link and copy it.");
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
        {token ? null : (
          <Button variant="secondary" onClick={share} disabled={sharing}>
            {sharing ? "Creating link..." : "Create share link"}
          </Button>
        )}
      </div>

      {token ? (
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-line bg-card p-4">
          <Input
            readOnly
            aria-label="Share link"
            value={link}
            onFocus={(e) => e.currentTarget.select()}
            className="min-w-0 flex-1 basis-64 font-mono text-xs"
          />
          <Button variant="secondary" onClick={copy}>
            {copied ? "Copied" : "Copy link"}
          </Button>
          <Button variant="secondary" onClick={revoke} disabled={sharing}>
            {sharing ? "Revoking..." : "Revoke link"}
          </Button>
          <p className="basis-full text-xs text-mute">
            Anyone with this link can read this report. It shows the saved report only, and revoking the link ends access.
          </p>
        </div>
      ) : null}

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
