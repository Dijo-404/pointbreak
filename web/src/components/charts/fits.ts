import results from "@/data/results.json";

export type Pb = { value: number; lo: number; hi: number };

export type ChartFit = {
  key: "haiku" | "luna";
  name: string;
  color: string;
  coef: number[];
  clean: Pb;
  full: Pb;
};

const colors = { haiku: "var(--haiku)", luna: "var(--luna)" } as const;

function pointbreak(fit: (typeof results.fits)["haiku"], degradation: number): Pb {
  const pb = fit.pointbreaks.find((p) => p.at.degradation === degradation);
  if (!pb) throw new Error(`missing pointbreak for degradation ${degradation}`);
  return { value: pb.natural, lo: pb.natural_ci95[0], hi: pb.natural_ci95[1] };
}

export function chartFits(): ChartFit[] {
  return (["haiku", "luna"] as const).map((key) => {
    const fit = results.fits[key];
    return {
      key,
      name: key === "haiku" ? "Haiku" : "Luna",
      color: colors[key],
      coef: fit.coef,
      clean: pointbreak(fit, 0),
      full: pointbreak(fit, 1),
    };
  });
}
