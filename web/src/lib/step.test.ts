import { beforeEach, describe, expect, it } from "vitest";
import { appOrigin, BATCH, batchSize, capReached, estimate, FLOOR_USD, validStepToken } from "@/lib/step";

const RUN = "0b7f0d3e-1c2a-4f5b-8d6e-123456789abc";
const OTHER = "9b7f0d3e-1c2a-4f5b-8d6e-123456789abc";

describe("estimate", () => {
  it("never drops below the floor", () => {
    expect(estimate(0)).toBe(FLOOR_USD);
    expect(estimate(0.01)).toBe(FLOOR_USD);
  });
  it("follows the dearest call seen", () => {
    expect(estimate(0.4)).toBe(0.4);
  });
});

describe("batchSize", () => {
  it("probes with one call first", () => {
    expect(batchSize(0)).toBe(1);
    expect(batchSize(1)).toBe(BATCH);
  });
});

describe("capReached", () => {
  it("allows a hold that lands exactly on the cap", () => {
    expect(capReached(1.95, 2, 0.05)).toBe(false);
  });
  it("refuses a hold past the cap", () => {
    expect(capReached(1.96, 2, 0.05)).toBe(true);
  });
});

describe("validStepToken", () => {
  beforeEach(() => {
    process.env.KEY_ENCRYPTION_SECRET = Buffer.alloc(32, 7).toString("base64");
  });

  async function tokenFor(id: string) {
    const { createHmac } = await import("node:crypto");
    return createHmac("sha256", process.env.KEY_ENCRYPTION_SECRET as string).update(`step:${id}`).digest("hex");
  }

  it("accepts the token for the same run", async () => {
    expect(validStepToken(RUN, await tokenFor(RUN))).toBe(true);
  });
  it("rejects a token for another run, garbage and empty", async () => {
    expect(validStepToken(RUN, await tokenFor(OTHER))).toBe(false);
    expect(validStepToken(RUN, "nope")).toBe(false);
    expect(validStepToken(RUN, "")).toBe(false);
  });
  it("rejects a token signed with another secret", async () => {
    const token = await tokenFor(RUN);
    process.env.KEY_ENCRYPTION_SECRET = Buffer.alloc(32, 9).toString("base64");
    expect(validStepToken(RUN, token)).toBe(false);
  });
});

describe("appOrigin", () => {
  it("prefers APP_ORIGIN and trims trailing slashes", () => {
    expect(appOrigin({ APP_ORIGIN: "https://pointbreak.example/", VERCEL_URL: "x.vercel.app" })).toBe("https://pointbreak.example");
  });
  it("falls back to VERCEL_URL, then localhost", () => {
    expect(appOrigin({ VERCEL_URL: "x.vercel.app" })).toBe("https://x.vercel.app");
    expect(appOrigin({})).toBe("http://localhost:3000");
    expect(appOrigin({ PORT: "4000" })).toBe("http://localhost:4000");
  });
});
