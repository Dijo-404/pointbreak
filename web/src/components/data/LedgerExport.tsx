"use client";

import { useState } from "react";
import { Button } from "@/components/ui";
import { saveText, toCsv } from "./download";
import type { LedgerRow } from "./types";

export function LedgerExport({
  rows,
  citation,
  meta,
}: {
  rows: LedgerRow[];
  citation: string;
  meta: Record<string, string | number>;
}) {
  const [note, setNote] = useState("");

  const csv = () =>
    toCsv([
      ["measurement", "model", "model_id", "value", "unit", "value_text", "interval_low", "interval_high", "interval_level", "evidence", "source"],
      ...rows.map((r) => [
        r.measurement,
        r.model,
        r.modelId,
        r.value,
        r.unit,
        r.valueText,
        r.lo,
        r.hi,
        r.lo === null ? "" : "95%",
        r.evidence,
        r.source,
      ]),
    ]);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(citation);
      setNote("Citation copied");
    } catch {
      setNote("Copy failed: select the citation text instead");
    }
  };

  return (
    <div className="no-print flex flex-wrap items-center gap-2">
      <Button variant="secondary" onClick={() => saveText("pointbreak-results-ledger.csv", csv(), "text/csv")}>
        Download CSV
      </Button>
      <Button
        variant="secondary"
        onClick={() =>
          saveText("pointbreak-results-ledger.json", JSON.stringify({ citation, ...meta, rows }, null, 2), "application/json")
        }
      >
        Download JSON
      </Button>
      <Button variant="secondary" onClick={copy}>
        Copy citation
      </Button>
      <span role="status" className="text-sm text-mute">
        {note}
      </span>
    </div>
  );
}
