import { describe, expect, it } from "vitest";
import { filterVisionModels } from "@/lib/eval/models";

const fixture = {
  data: [
    {
      id: "openai/gpt-4o-mini",
      name: "OpenAI: GPT-4o-mini",
      architecture: { modality: "text+image->text", input_modalities: ["text", "image"] },
      pricing: { prompt: "0.00000015", completion: "0.0000006" },
    },
    {
      id: "meta-llama/llama-3-8b",
      name: "Llama 3 8B",
      architecture: { modality: "text->text", input_modalities: ["text"] },
      pricing: { prompt: "0.00000003" },
    },
    {
      id: "old/vision",
      name: "Old Vision",
      architecture: { modality: "text+image->text" },
      pricing: { prompt: "0.000002" },
    },
    {
      id: "openrouter/auto",
      name: "Auto Router",
      architecture: { input_modalities: ["text", "image"] },
      pricing: { prompt: "-1" },
    },
    { id: "image/out", architecture: { modality: "text->text+image" }, pricing: {} },
  ],
};

describe("filterVisionModels", () => {
  it("keeps only models that accept image input", () => {
    expect(filterVisionModels(fixture).map((m) => m.id)).toEqual([
      "openai/gpt-4o-mini",
      "old/vision",
      "openrouter/auto",
    ]);
  });

  it("converts the per-token price to USD per 1M input tokens", () => {
    const [mini, old, auto] = filterVisionModels(fixture);
    expect(mini.pricing).toBeCloseTo(0.15, 6);
    expect(old.pricing).toBeCloseTo(2, 6);
    expect(auto.pricing).toBeNull();
  });

  it("returns an empty list for a malformed payload", () => {
    expect(filterVisionModels(null)).toEqual([]);
    expect(filterVisionModels({ data: "x" })).toEqual([]);
  });
});
