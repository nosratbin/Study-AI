import { parseMarkdown } from "../markdown";
import { mathSvg, speakTex, svgUri } from "../math";
import { parseMarkdown as parseTutor, plainText } from "@/components/tutor/markdown";

const kinds = (md: string) => {
  const b = parseMarkdown(md)[0];
  return b.type === "paragraph" ? b.content.map((n) => (n.type === "math" ? `[${n.tex}]` : n.type === "text" ? n.text : n.type)) : [b.type];
};

describe("formulas in Markdown", () => {
  it("finds inline formulas", () => {
    expect(kinds("rate $\\eta$, $x$ and \\(a_1 * b_2 * c\\).")).toEqual(["rate ", "[\\eta]", ", ", "[x]", " and ", "[a_1 * b_2 * c]", "."]);
    expect(kinds("**so $a*b$ grows**")).toEqual(["so ", "[a*b]", " grows"]);
  });
  it("keeps prices and code as text", () => {
    expect(kinds("from $5 to $10")).toEqual(["from $5 to $10"]);
    expect(kinds("0.002 TB × $5 = $7.20. Then \\$3")).toEqual(["0.002 TB × $5 = $7.20. Then $3"]);
    expect(kinds("`$a$`")).toEqual(["code"]);
  });
  it("finds formulas on their own lines", () => {
    const tex = (md: string) => parseMarkdown(md).map((b) => (b.type === "math" ? b.tex : b.type));
    expect(tex("Text\n$$x = 1$$\nmore")).toEqual(["paragraph", "x = 1", "paragraph"]);
    expect(tex("$$\na\n+ b\n$$")).toEqual(["a\n+ b"]);
    expect(tex("\\[x\\]")).toEqual(["x"]);
    expect(tex("$$ never closed")).toEqual(["paragraph"]);
    expect(parseTutor("So:\n\\[\nx^2\n\\]\nDone").map((b) => b.type)).toEqual(["paragraph", "math", "paragraph"]);
    expect(plainText("area $\\pi r^2$")).toBe("area pi r squared");
  });
});

describe("drawing", () => {
  it("measures and colours a formula", () => {
    const svg = mathSvg("\\frac{1}{n}\\sum_{i=1}^{n} x_i^2", true)!;
    expect(svg.width).toBeGreaterThan(3);
    expect(svg.height).toBeGreaterThan(2);
    expect(svg.depth).toBeGreaterThan(1);
    const xml = atob(svgUri(svg, "#111110", 100, 50).split(",")[1]);
    expect(xml).toContain('width="100"');
    expect(xml).toContain('fill="#111110"');
    expect(xml).not.toContain("currentColor");
  });
  it("gives up on broken formulas and Bangla text", () => {
    expect(mathSvg("\\frac{1", false)).toBeNull();
    expect(mathSvg("\\nosuchthing", false)).toBeNull();
    expect(mathSvg("\\text{বাংলা}", false)).toBeNull();
  });
  it("has a spoken form", () => {
    expect(speakTex("\\frac{a}{b} + x_1^2")).toBe("a over b + x sub 1 squared");
  });
});

/** Every formula in the lessons must be drawable. */
it("draws every formula of the course files", () => {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const fs = require("fs"), path = require("path");
  const dir = path.resolve(process.cwd(), "../backend/app/content/courses");
  const bad: string[] = [];
  let count = 0;
  const visit = (x: unknown, display: boolean): void => {
    if (Array.isArray(x)) return x.forEach((y) => visit(y, display));
    if (!x || typeof x !== "object") return;
    const n = x as { type?: string; tex?: string };
    if (n.type === "math" && n.tex) {
      count++;
      if (!mathSvg(n.tex, display)) bad.push(n.tex);
    } else Object.values(x).forEach((y) => visit(y, false));
  };
  for (const f of fs.readdirSync(dir)) if (f.endsWith(".md")) visit(parseMarkdown(fs.readFileSync(path.join(dir, f), "utf8")), true);
  expect(bad).toEqual([]);
  expect(count).toBeGreaterThan(50);
});
