"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button, Notice } from "@/components/ui";
import { api, errorMessage } from "@/components/app/api";

export function KeyDeleteButton({ id, label }: { id: string; label: string }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function remove() {
    if (busy) return;
    if (!window.confirm(`Delete the key "${label}"?`)) return;
    setBusy(true);
    setError(null);
    try {
      await api(`/api/keys/${id}`, { method: "DELETE" });
      const status = document.getElementById("keys-status");
      if (status) status.textContent = `Key ${label} deleted.`;
      document.getElementById("keys-heading")?.focus();
      router.refresh();
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }

  return (
    <div className="flex shrink-0 flex-col items-end gap-2">
      <Button
        variant="secondary"
        className="aria-disabled:opacity-50"
        onClick={remove}
        aria-disabled={busy || undefined}
        aria-label={`Delete key ${label}`}
      >
        {busy ? "Deleting..." : "Delete"}
      </Button>
      {error ? <Notice tone="bad">{error}</Notice> : null}
    </div>
  );
}
