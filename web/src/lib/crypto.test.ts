import { beforeEach, describe, expect, it } from "vitest";
import { decrypt, encrypt } from "@/lib/crypto";

const SECRET = Buffer.alloc(32, 7).toString("base64");

describe("crypto", () => {
  beforeEach(() => {
    process.env.KEY_ENCRYPTION_SECRET = SECRET;
  });

  it("round-trips a value in the v1 format", () => {
    const blob = encrypt("sk-or-test-1234");
    expect(blob.startsWith("v1.")).toBe(true);
    expect(blob.split(".")).toHaveLength(4);
    expect(blob).not.toContain("sk-or-test");
    expect(decrypt(blob)).toBe("sk-or-test-1234");
  });

  it("rejects a tampered ciphertext", () => {
    const [v, iv, tag, body] = encrypt("secret-value").split(".");
    const flipped = (body[0] === "A" ? "B" : "A") + body.slice(1);
    expect(() => decrypt([v, iv, tag, flipped].join("."))).toThrow("Could not decrypt");
  });

  it("rejects a tampered tag", () => {
    const [v, iv, tag, body] = encrypt("secret-value").split(".");
    const flipped = (tag[0] === "A" ? "B" : "A") + tag.slice(1);
    expect(() => decrypt([v, iv, flipped, body].join("."))).toThrow("Could not decrypt");
  });

  it("fails clearly when the secret is missing or the wrong length, without echoing it", () => {
    delete process.env.KEY_ENCRYPTION_SECRET;
    expect(() => encrypt("x")).toThrow("KEY_ENCRYPTION_SECRET is not set");
    const short = Buffer.alloc(16, 9).toString("base64");
    process.env.KEY_ENCRYPTION_SECRET = short;
    try {
      encrypt("x");
      expect.unreachable();
    } catch (err) {
      expect((err as Error).message).toContain("32 bytes");
      expect((err as Error).message).not.toContain(short);
    }
  });
});
