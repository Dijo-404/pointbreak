import type { Metadata } from "next";
import { PageHeader } from "@/components/ui";
import { NewRunForm } from "@/components/app/NewRunForm";
import { listKeys } from "@/lib/runs";

export const metadata: Metadata = { title: "New run | Pointbreak" };

export default async function NewRunPage() {
  const keys = await listKeys();

  return (
    <>
      <PageHeader
        title="New run"
        lead="Choose a model and a scope. The run is saved as queued, then you start it on the run page, where you can also pause, resume or cancel."
      />
      <div className="max-w-2xl">
        <NewRunForm keys={keys} />
      </div>
    </>
  );
}
