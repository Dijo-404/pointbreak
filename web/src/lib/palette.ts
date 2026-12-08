const MODEL_COLOR: Record<string, string> = {
  haiku: "var(--haiku)",
  luna: "var(--luna)",
  gemini: "var(--gemini)",
  gemma: "var(--gemma)",
  llama4: "var(--llama4)",
  qwen: "var(--qwen)",
};

export const modelColor = (alias: string) => MODEL_COLOR[alias] ?? "var(--mute)";
