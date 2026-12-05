import type { Metadata } from "next";
import { Card, PageHeader } from "@/components/ui";
import { KeyDeleteButton } from "@/components/app/KeyDeleteButton";
import { KeyForm } from "@/components/app/KeyForm";
import { formatDate } from "@/components/app/format";
import { listKeys } from "@/lib/runs";

export const metadata: Metadata = { title: "Keys | Pointbreak" };

export default async function KeysPage() {
  const keys = await listKeys();

  return (
    <>
      <PageHeader
        title="Keys"
        lead="We check the key with OpenRouter and store it encrypted; it is never shown again. It is used only to call the model you choose, and you can delete it any time."
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <h2 id="keys-heading" tabIndex={-1} className="font-display mb-4 text-xl focus:outline-none">
            Your keys
          </h2>
          <p id="keys-status" role="status" className="sr-only" />
          {keys.length === 0 ? (
            <p className="text-sm text-mute">No keys yet. Add an OpenRouter key to start a run.</p>
          ) : (
            <ul className="divide-y divide-line">
              {keys.map((key) => (
                <li key={key.id} className="flex items-center justify-between gap-3 py-3">
                  <div className="min-w-0">
                    <p className="truncate font-medium">{key.label}</p>
                    <p className="tabnum text-xs text-mute">
                      Ends in {key.last4}, added {formatDate(key.created_at)}
                    </p>
                  </div>
                  <KeyDeleteButton id={key.id} label={key.label} />
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card>
          <h2 className="font-display mb-4 text-xl">Add an OpenRouter key</h2>
          <KeyForm />
        </Card>
      </div>
    </>
  );
}
