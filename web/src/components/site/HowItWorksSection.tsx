import { chartFits } from "@/components/charts/fits";
import { allTasks } from "@/lib/bench";
import results from "@/data/results.json";
import { HowItWorksPanels, type Rung, type TwinPair } from "./HowItWorksPanels";

const byPipes = (a: { params: { n_pipes: number } }, b: { params: { n_pipes: number } }) => a.params.n_pipes - b.params.n_pipes;

export function HowItWorksSection() {
  const all = allTasks();
  const mains = all.filter((t) => t.twinOf === null);
  const tier = (name: "easy" | "frontier" | "beyond") => mains.filter((t) => t.tier === name).sort(byPipes);
  const easy = tier("easy")[0];
  const frontier = tier("frontier");
  const beyond = tier("beyond");
  const rungs: Rung[] = [easy, frontier[Math.floor(frontier.length / 2)], beyond[beyond.length - 1]].map((t) => ({
    id: t.id,
    image: t.image,
    pipes: t.params.n_pipes,
    degradation: t.params.degradation,
    tier: t.tier,
  }));

  const diffSize = (main: (typeof frontier)[number], twin: (typeof all)[number]) =>
    twin.answer.filter((f) => !main.answer.includes(f)).length + main.answer.filter((f) => !twin.answer.includes(f)).length;
  const pair = frontier
    .map((main) => ({ main, twin: all.find((t) => t.twinOf === main.id) }))
    .filter((p): p is { main: (typeof frontier)[number]; twin: (typeof all)[number] } => Boolean(p.twin))
    .map((p) => ({ ...p, size: diffSize(p.main, p.twin) }))
    .filter((p) => p.size > 0)
    .sort((a, b) => a.size - b.size || a.main.params.n_pipes - b.main.params.n_pipes)[0];
  const twin: TwinPair | null = pair
    ? {
        main: { id: pair.main.id, image: pair.main.image, pipes: pair.main.params.n_pipes },
        twin: { id: pair.twin.id, image: pair.twin.image },
        flip: pair.twin.flip ?? "",
        gained: pair.twin.answer.filter((f) => !pair.main.answer.includes(f)),
        lost: pair.main.answer.filter((f) => !pair.twin.answer.includes(f)),
      }
    : null;

  const t = results.tiers;
  return (
    <HowItWorksPanels
      rungs={rungs}
      range={results.range}
      fit={chartFits().find((f) => f.key === "haiku")!}
      twin={twin}
      tiers={[
        { name: "Easy", count: tier("easy").length, rule: `${Math.round(t.easyMin * 100)}% or higher` },
        { name: "Frontier", count: frontier.length, rule: `${Math.round(t.frontierLow * 100)} to ${Math.round(t.frontierHigh * 100)}%` },
        { name: "Beyond", count: beyond.length, rule: `${Math.round(t.beyondMax * 100)}% or lower` },
      ]}
    />
  );
}
