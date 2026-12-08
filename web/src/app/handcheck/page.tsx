import type { Metadata } from "next";
import { HandCheck } from "@/components/data/HandCheck";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SiteHeader } from "@/components/site/SiteHeader";
import { getUser } from "@/lib/supabase/server";
import handcheck from "@/data/handcheck.json";
import summary from "@/data/summary_check.json";

export const metadata: Metadata = {
  title: "Hand check | Pointbreak",
  description: "Trace ten benchmark images by hand and audit thirty summary boxes, then compare your traces with the key.",
};

export default async function HandCheckPage() {
  const signedIn = Boolean(await getUser());
  return (
    <>
      <SiteHeader signedIn={signedIn} />
      <main id="main" tabIndex={-1} className="mx-auto w-full min-w-0 max-w-6xl space-y-10 px-4 py-10 outline-none">
        <header className="space-y-4">
          <h1 className="font-display text-4xl tracking-tight sm:text-5xl">Hand check</h1>
          <p className="max-w-2xl text-base leading-relaxed">
            <span className="text-ink">Trace the water by eye, then compare with the key.</span>{" "}
            <span className="text-mute">
              The key appears only after you finish. Results stay in this browser, and the download is the same Markdown
              sheet the repository keeps.
            </span>
          </p>
        </header>
        <HandCheck tasks={handcheck} sections={summary} />
      </main>
      <SiteFooter />
    </>
  );
}
