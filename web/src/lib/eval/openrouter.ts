export const OPENROUTER_BASE = process.env.OPENROUTER_BASE_URL ?? "https://openrouter.ai/api/v1";
const URL = `${OPENROUTER_BASE}/chat/completions`;

export class ProviderError extends Error {
  constructor(readonly status: number) {
    super(`OpenRouter returned HTTP ${status}`);
    this.name = "ProviderError";
  }
}

export interface ModelReply {
  text: string;
  costUsd: number | null;
  promptTokens: number | null;
  completionTokens: number | null;
  latencyMs: number;
  finishReason: string | null;
}

export async function askModel(opts: {
  apiKey: string;
  model: string;
  system: string;
  question: string;
  image: Buffer;
}): Promise<ModelReply> {
  const started = Date.now();
  const res = await fetch(URL, {
    method: "POST",
    headers: { Authorization: `Bearer ${opts.apiKey}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      model: opts.model,
      temperature: 0,
      max_tokens: 6000,
      usage: { include: true },
      messages: [
        { role: "system", content: opts.system },
        {
          role: "user",
          content: [
            { type: "image_url", image_url: { url: `data:image/png;base64,${opts.image.toString("base64")}` } },
            { type: "text", text: opts.question },
          ],
        },
      ],
    }),
    signal: AbortSignal.timeout(70_000),
  });
  const latencyMs = Date.now() - started;
  if (!res.ok) throw new ProviderError(res.status);

  const data = await res.json();
  const content = data?.choices?.[0]?.message?.content;
  const text = Array.isArray(content)
    ? content.map((part) => (part?.type === "text" && typeof part.text === "string" ? part.text : "")).join("")
    : typeof content === "string"
      ? content
      : "";
  const usage = data?.usage ?? {};
  return {
    text,
    costUsd: typeof usage.cost === "number" ? usage.cost : null,
    promptTokens: typeof usage.prompt_tokens === "number" ? usage.prompt_tokens : null,
    completionTokens: typeof usage.completion_tokens === "number" ? usage.completion_tokens : null,
    latencyMs,
    finishReason: typeof data?.choices?.[0]?.finish_reason === "string" ? data.choices[0].finish_reason : null,
  };
}
