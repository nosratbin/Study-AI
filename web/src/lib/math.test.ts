import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Markdown } from "../components/learning/markdown";
import { prepareMath } from "./math";

const html = (md: string) => renderToStaticMarkup(Markdown({ children: md }));

describe("prepareMath", () => {
  it("keeps formulas", () => {
    expect(prepareMath("the rate $\\eta$ and $x^2$.")).toBe("the rate $\\eta$ and $x^2$.");
    expect(prepareMath("\\(a_1\\) and \\( b \\)")).toBe("$a_1$ and $b$");
  });
  it("keeps prices as text", () => {
    expect(prepareMath("from $5 to $10")).toBe("from \\$5 to \\$10");
    expect(prepareMath("720 × 0.002 TB × $5 = $7.20.")).toBe("720 × 0.002 TB × \\$5 = \\$7.20.");
    expect(prepareMath("units of $100,000")).toBe("units of \\$100,000");
    expect(prepareMath("already \\$5")).toBe("already \\$5");
  });
  it("puts display formulas on their own lines", () => {
    expect(prepareMath("a\n\n$$x = 1$$\n\nb")).toBe("a\n\n$$\nx = 1\n$$\n\nb");
    expect(prepareMath("\\[\nx = 1\n\\]")).toBe("$$\nx = 1\n$$");
    expect(prepareMath("> $$x$$")).toBe("> $$\n> x\n> $$");
  });
  it("leaves code alone", () => {
    const code = "```js\nconst a = `${x} $5`;\n```\nand `$HOME` costs $5";
    expect(prepareMath(code)).toBe("```js\nconst a = `${x} $5`;\n```\nand `$HOME` costs \\$5");
  });
});

describe("rendered lessons", () => {
  it("draws formulas and never links from one", () => {
    expect(html("$x^2$")).toContain('class="katex"');
    expect(html("$$x^2$$")).toContain("katex-display");
    expect(html("from $5 to $10")).not.toContain('class="katex');
    expect(html("$\\href{javascript:alert(1)}{x}$")).not.toContain("href=");
  });
  it("draws every formula of the course files", () => {
    const dir = join(process.cwd(), "../backend/app/content/courses");
    let formulas = 0;
    for (const f of readdirSync(dir).filter((n) => n.endsWith(".md"))) {
      const out = html(readFileSync(join(dir, f), "utf8"));
      expect(out, f).not.toContain("katex-error");
      formulas += out.split('class="katex"').length - 1;
    }
    expect(formulas).toBeGreaterThan(50);
  }, 60_000);
});
