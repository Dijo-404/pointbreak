import { ButtonLink, Card } from "@/components/ui";
import { chartFits } from "@/components/charts/fits";
import { LandingHero } from "@/components/site/LandingHero";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SiteHeader } from "@/components/site/SiteHeader";
import { getUser } from "@/lib/supabase/server";
import bench from "@/data/benchmark.server.json";
import results from "@/data/results.json";

const steps = [
  {
    title: "Generate",
    text: "A scene sampler builds a pipe network with valves, fixtures and overpasses. A crossing can look like a joint, so the picture is ambiguous on purpose.",
  },
  {
    title: "Search",
    text: "Sobol points and a logistic fit find where each model drops to 50 percent along pipe count, crossing rate and image degradation.",
  },
  {
    title: "Score",
    text: "Tasks are binned by the reference model's predicted accuracy. Frontier tasks get a counterfactual twin that flips one valve.",
  },
];

const actions = [
  {
    title: "Run your model on the benchmark",
    text: "Add an OpenRouter key, pick a model and a spend cap, and run the quick or full benchmark.",
    href: "/signup",
    label: "Run your model",
  },
  {
    title: "Review every task",
    text: "Open each image with its question, the model's answer and the stored reference, and see why it was right or wrong.",
    href: "/benchmark",
    label: "Browse the benchmark",
  },
  {
    title: "Export a research report",
    text: "Download a Markdown or HTML report built from your run's results, with intervals and the limits stated.",
    href: "/results",
    label: "See the results",
  },
];

export default async function Home() {
  const signedIn = Boolean(await getUser());
  const main = bench.filter((t) => t.twinOf === null);
  const twins = bench.filter((t) => t.twinOf !== null);
  const tierCards = [
    {
      name: "Easy",
      count: main.filter((t) => t.tier === "easy").length,
      rule: `Reference model predicts 0.8 or higher accuracy.`,
    },
    {
      name: "Frontier",
      count: main.filter((t) => t.tier === "frontier").length,
      rule: `Reference model predicts 0.35 to 0.65 accuracy. Each has a twin that flips one valve.`,
      twins: twins.length,
    },
    {
      name: "Beyond",
      count: main.filter((t) => t.tier === "beyond").length,
      rule: `Reference model predicts 0.2 or lower accuracy.`,
    },
  ];

  return (
    <>
      <SiteHeader signedIn={signedIn} />
      <main id="main" className="mx-auto max-w-6xl space-y-20 px-4 py-12">
        <LandingHero fits={chartFits()} />

        <section aria-labelledby="how" className="space-y-6">
          <h2 id="how" className="font-display text-3xl">How it works</h2>
          <ol className="grid gap-4 md:grid-cols-3">
            {steps.map((s, i) => (
              <li key={s.title}>
                <Card className="h-full">
                  <p className="tabnum text-xs text-mute">Step {i + 1}</p>
                  <h3 className="font-display mt-1 text-xl">{s.title}</h3>
                  <p className="mt-2 text-sm text-mute">{s.text}</p>
                </Card>
              </li>
            ))}
          </ol>
        </section>

        <section aria-labelledby="do" className="space-y-6">
          <h2 id="do" className="font-display text-3xl">What you can do here</h2>
          <div className="grid gap-4 md:grid-cols-3">
            {actions.map((a) => (
              <Card key={a.title} className="flex flex-col">
                <h3 className="font-display text-xl">{a.title}</h3>
                <p className="mt-2 flex-1 text-sm text-mute">{a.text}</p>
                <div className="mt-5">
                  <ButtonLink href={a.href} variant={a.href === "/signup" ? "primary" : "secondary"}>
                    {a.label}
                  </ButtonLink>
                </div>
              </Card>
            ))}
          </div>
        </section>

        <section aria-labelledby="tiers" className="space-y-6">
          <div>
            <h2 id="tiers" className="font-display text-3xl">The benchmark tiers</h2>
            <p className="mt-2 max-w-2xl text-sm text-mute">
              Tiers are set by the reference models&apos; predicted accuracy on each task, not by hand.
            </p>
          </div>
          <div className="grid gap-4 md:grid-cols-3">
            {tierCards.map((t) => (
              <Card key={t.name}>
                <h3 className="font-display text-xl">{t.name}</h3>
                <p className="tabnum mt-2 text-3xl font-display">{t.count} tasks</p>
                {"twins" in t ? <p className="tabnum text-sm text-mute">{t.twins} counterfactual twins</p> : null}
                <p className="mt-3 text-sm text-mute">{t.rule}</p>
              </Card>
            ))}
          </div>
          <p className="text-sm text-mute">
            Limits: the fitted curves come from {results.fits.haiku.n} calls per model on one task family and two
            models. The intervals overlap, so the pointbreaks are estimates, not measured thresholds.
          </p>
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
