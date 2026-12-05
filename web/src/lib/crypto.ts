import { createCipheriv, createDecipheriv, randomBytes } from "node:crypto";

const VERSION = "v1";

function secretKey(): Buffer {
  const raw = process.env.KEY_ENCRYPTION_SECRET;
  if (!raw) throw new Error("KEY_ENCRYPTION_SECRET is not set.");
  const key = Buffer.from(raw, "base64");
  if (key.length !== 32) throw new Error("KEY_ENCRYPTION_SECRET must be base64 that decodes to 32 bytes.");
  return key;
}

export function encrypt(plain: string): string {
  const iv = randomBytes(12);
  const cipher = createCipheriv("aes-256-gcm", secretKey(), iv);
  const body = Buffer.concat([cipher.update(plain, "utf8"), cipher.final()]);
  const parts = [iv, cipher.getAuthTag(), body].map((part) => part.toString("base64url"));
  return [VERSION, ...parts].join(".");
}

export function decrypt(blob: string): string {
  const [version, iv, tag, body, extra] = blob.split(".");
  if (version !== VERSION || !iv || !tag || !body || extra !== undefined) {
    throw new Error("Stored value has an unknown format.");
  }
  const key = secretKey();
  try {
    const decipher = createDecipheriv("aes-256-gcm", key, Buffer.from(iv, "base64url"));
    decipher.setAuthTag(Buffer.from(tag, "base64url"));
    return Buffer.concat([decipher.update(Buffer.from(body, "base64url")), decipher.final()]).toString("utf8");
  } catch {
    throw new Error("Could not decrypt the stored value.");
  }
}
