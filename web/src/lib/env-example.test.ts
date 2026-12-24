// Deploys don't copy env vars: every variable the web code reads must be listed in web/.env.example, so the person
// deploying sees it. NODE_ENV and CI are set by the tooling.
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const WEB = join(__dirname, "..", "..");
const TOOLING = new Set(["NODE_ENV", "CI"]);

function readEnvNames(source: string): string[] {
  return [...source.matchAll(/process\.env\.([A-Z][A-Z0-9_]*)/g)].map((m) => m[1]);
}

describe("web/.env.example", () => {
  it("lists every process.env variable the app reads", () => {
    const files = readdirSync(join(WEB, "src"), { recursive: true, encoding: "utf8" })
      .filter((f) => /\.(ts|tsx)$/.test(f))
      .map((f) => join(WEB, "src", f));
    const used = new Set([join(WEB, "next.config.ts"), ...files].flatMap((f) => readEnvNames(readFileSync(f, "utf8"))));
    const listed = new Set([...readFileSync(join(WEB, ".env.example"), "utf8").matchAll(/^#?\s*([A-Z][A-Z0-9_]*)=/gm)].map((m) => m[1]));
    const missing = [...used].filter((name) => !TOOLING.has(name) && !listed.has(name)).sort();
    expect(missing, "Add these to web/.env.example (and to Vercel, see docs/DEPLOYMENT.md)").toEqual([]);
  }, 30_000); // reads every source file, which can pass the default 5 s on a busy machine

  // Local config must not lag the example; absent in CI.
  it.skipIf(!existsSync(join(WEB, ".env.local")))("has every name in web/.env.local too", () => {
    const names = (file: string) => new Set([...readFileSync(join(WEB, file), "utf8").matchAll(/^\s*#?\s*([A-Z][A-Z0-9_]*)=/gm)].map((m) => m[1]));
    const local = names(".env.local");
    const missing = [...names(".env.example")].filter((name) => !local.has(name)).sort();
    expect(missing, "Add these to web/.env.local (empty for a secret you don't have yet)").toEqual([]);
  });
});
