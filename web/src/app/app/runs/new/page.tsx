import { PageHeader } from "@/components/ui";
import { NewRunForm } from "@/components/app/NewRunForm";
import { listKeys } from "@/lib/runs";

export default async function NewRunPage() {
  const keys = await listKeys();

  return (
    <>
      <PageHeader
        title="New run"
        lead="Choose a model and a scope, then start. You can pause, resume or cancel from the run page."
      />
      <div className="max-w-2xl">
        <NewRunForm keys={keys} />
      </div>
    </>
  );
}
