import { OPENROUTER_BASE } from "@/lib/eval/openrouter";

export interface VisionModel {
  id: string;
  name: string;
  pricing: number | null;
}

interface RawModel {
  id?: unknown;
  name?: unknown;
  architecture?: { input_modalities?: unknown; modality?: unknown };
  pricing?: { prompt?: unknown };
}

function acceptsImages(m: RawModel) {
  const input = m.architecture?.input_modalities;
  if (Array.isArray(input)) return input.includes("image");
  const modality = m.architecture?.modality;
  return typeof modality === "string" && modality.split("->")[0].includes("image");
}

export function filterVisionModels(raw: unknown): VisionModel[] {
  const data = (raw as { data?: unknown } | null)?.data;
  if (!Array.isArray(data)) return [];
  return (data as RawModel[])
    .filter((m) => typeof m?.id === "string" && acceptsImages(m))
    .map((m) => {
      const perToken = Number(m.pricing?.prompt);
      return {
        id: m.id as string,
        name: typeof m.name === "string" ? m.name : (m.id as string),
        pricing: m.pricing?.prompt != null && perToken >= 0 ? perToken * 1e6 : null,
      };
    });
}

export async function loadVisionModels(): Promise<VisionModel[] | null> {
  try {
    const res = await fetch(`${OPENROUTER_BASE}/models`, {
      next: { revalidate: 3600 },
      signal: AbortSignal.timeout(5_000),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const models = filterVisionModels(await res.json());
    if (models.length === 0) throw new Error("no models in response");
    return models;
  } catch (e) {
    console.error("OpenRouter model list unavailable", e);
    return null;
  }
}
