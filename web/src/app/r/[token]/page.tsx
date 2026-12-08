import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SiteHeader } from "@/components/site/SiteHeader";
import { formatDate } from "@/components/app/format";
import { parseMarkdown, type MdBlock } from "@/lib/report-md";
import { adminClient } from "@/lib/supabase/admin";
import { getUser } from "@/lib/supabase/server";

export const metadata: Metadata = {
  title: "Shared report | Pointbreak",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};

const TOKEN_RE = /^[A-Za-z0-9_-]{32}$/;

function Block({ block }: { block: MdBlock }) {
  if (block.kind === "h") {
    return block.level === 1 ? (
      <h1 className="font-display text-3xl tracking-tight sm:text-4xl">{block.text}</h1>
    ) : (
      <h2 className={block.level === 2 ? "font-display border-t border-line pt-8 text-2xl" : "font-display pt-2 text-lg"}>
        {block.text}
      </h2>
    );
  }
  if (block.kind === "ul") {
    return (
      <ul className="list-disc space-y-1 pl-5 text-sm text-mute">
        {block.items.map((item, i) => (
          <li key={i} className="wrap-anywhere">
            {item}
          </li>
        ))}
      </ul>
    );
  }
  if (block.kind === "table") {
    return (
      <div className="overflow-x-auto rounded-xl border border-line bg-card">
        <table className="w-full min-w-[560px] text-left text-sm">
          <thead className="border-b border-line">
            <tr>
              {block.head.map((cell, i) => (
                <th key={i} scope="col" className="eyebrow px-4 py-3 font-normal">
                  {cell}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="tabnum">
            {block.rows.map((row, i) => (
              <tr key={i} className="border-b border-line last:border-0">
                {row.map((cell, j) => (
                  <td key={j} className="px-4 py-3">
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }
  return <p className="text-sm leading-relaxed text-mute">{block.text}</p>;
}

export default async function SharedReportPage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params;
  if (!TOKEN_RE.test(token)) notFound();

  const { data } = await adminClient()
    .from("reports")
    .select("markdown, created_at")
    .eq("share_token", token)
    .maybeSingle();
  if (!data) notFound();

  return (
    <>
      <SiteHeader signedIn={Boolean(await getUser())} />
      <main id="main" tabIndex={-1} className="mx-auto w-full min-w-0 max-w-4xl space-y-6 px-4 py-10 outline-none">
        <p className="text-xs text-mute">Shared read-only report, created {formatDate(data.created_at as string)}.</p>
        {parseMarkdown(data.markdown as string).map((block, i) => (
          <Block key={i} block={block} />
        ))}
      </main>
      <SiteFooter />
    </>
  );
}
