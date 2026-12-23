/**
 * LaTeX in lessons and tutor replies: finds formulas in Markdown and draws them as SVG with MathJax (pure JS, no WebView).
 * Formulas are $…$ (no space inside the dollars, no digit after the last one, so "$5 to $10" stays text), $$…$$, \(…\)
 * and \[…\]. Same rules as web/src/lib/math.ts.
 */
export type MathNode = { type: "math"; tex: string; /** Read by screen readers. */ text: string };

const INLINE = /\$\$([\s\S]+?)\$\$|\$(?=[^\s$])((?:\\[\s\S]|[^\\$\n])*?[^\s\\]|[^\s\\$])\$(?!\d)|\\\(([^\n]+?)\\\)/y;

export function readInlineMath(src: string, at: number): { node: MathNode; end: number } | null {
  if (src[at] !== "$" && src[at] !== "\\") return null;
  INLINE.lastIndex = at;
  const m = INLINE.exec(src);
  return m ? { node: mathNode(m[1] ?? m[2] ?? m[3]), end: INLINE.lastIndex } : null;
}

/** A formula that has its lines to itself, starting at line `i`. An unclosed one (a reply cut short) stays text. */
export function readMathBlock(lines: string[], i: number): { node: MathNode; next: number } | null {
  const open = /^\s*(\$\$|\\\[)(.*)$/.exec(lines[i]);
  if (!open) return null;
  const close = open[1] === "$$" ? "$$" : "\\]";
  const tex: string[] = [];
  for (let j = i, line = open[2]; ; line = lines[j]) {
    const end = line.indexOf(close);
    if (end !== -1) {
      if (line.slice(end + 2).trim()) return null;
      tex.push(line.slice(0, end));
      const node = mathNode(tex.join("\n"));
      return node.tex ? { node, next: j + 1 } : null;
    }
    tex.push(line);
    if (++j >= lines.length || !lines[j].trim()) return null;
  }
}

export const mathNode = (tex: string): MathNode => ({ type: "math", tex: tex.trim(), text: speakTex(tex) });

/** A rough spoken form: `\frac{a}{b}` becomes "a over b", `x^2` "x to the power 2". */
export function speakTex(tex: string): string {
  return tex
    .replace(/\\(?:left|right|big|Big|quad|qquad|text|mathrm|mathbf|begin|end|[dt]?frac(?=\s*\{[^{}]*\{))(?![a-zA-Z])/g, " ")
    .replace(/\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}/g, " $1 over $2 ")
    .replace(/\^\s*\{?\s*2\s*\}?(?!\d)/g, " squared ")
    .replace(/\^/g, " to the power ")
    .replace(/_/g, " sub ")
    .replace(/\\([a-zA-Z]+)/g, " $1 ")
    .replace(/[\\{}&]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

export interface MathSvg {
  /** `<svg>` source; its colour is `currentColor`. */
  xml: string;
  /** Sizes in em of the text around it. `depth` is how far it hangs below the baseline. */
  width: number;
  height: number;
  depth: number;
}

let convert: ((tex: string, display: boolean) => string) | null = null;

/** MathJax is loaded with the first formula, not at app start. */
function load() {
  /* eslint-disable @typescript-eslint/no-require-imports */
  const { mathjax } = require("mathjax-full/js/mathjax.js");
  const { TeX } = require("mathjax-full/js/input/tex.js");
  const { SVG } = require("mathjax-full/js/output/svg.js");
  const { liteAdaptor } = require("mathjax-full/js/adaptors/liteAdaptor.js");
  const { RegisterHTMLHandler } = require("mathjax-full/js/handlers/html.js");
  require("mathjax-full/js/input/tex/base/BaseConfiguration.js");
  require("mathjax-full/js/input/tex/ams/AmsConfiguration.js");
  /* eslint-enable @typescript-eslint/no-require-imports */
  const adaptor = liteAdaptor();
  RegisterHTMLHandler(adaptor);
  const doc = mathjax.document("", { InputJax: new TeX({ packages: ["base", "ams"] }), OutputJax: new SVG({ fontCache: "none" }) });
  return (tex: string, display: boolean): string => adaptor.innerHTML(doc.convert(tex, { display }));
}

const EX = 0.431; // MathJax's font: 1ex = 0.431em
const MAX_TEX = 2000;
const cache = new Map<string, MathSvg | null>();

/** null when the formula can't be drawn (a mistake in it, or Bangla text, whose letters MathJax would pull apart). */
export function mathSvg(tex: string, display: boolean): MathSvg | null {
  const key = `${display ? "d" : "i"}${tex}`;
  const hit = cache.get(key);
  if (hit !== undefined) return hit;
  let out: MathSvg | null = null;
  try {
    if (tex.length <= MAX_TEX) {
      const xml = (convert ??= load())(tex, display);
      const num = (re: RegExp) => Number(re.exec(xml)?.[1]) * EX;
      const width = num(/ width="([\d.]+)ex"/);
      const height = num(/ height="([\d.]+)ex"/);
      if (width > 0 && height > 0 && !xml.includes("merror") && !xml.includes("<text")) {
        out = { xml, width, height, depth: num(/vertical-align: -([\d.]+)ex/) || 0 };
      }
    }
  } catch {
    out = null;
  }
  if (cache.size > 500) cache.clear();
  cache.set(key, out);
  return out;
}

/** An image source for the formula in one colour, `width` × `height` pixels large. */
export function svgUri(svg: MathSvg, color: string, width: number, height: number): string {
  const xml = svg.xml
    .replace(/ width="[\d.]+ex"/, ` width="${Math.round(width)}"`)
    .replace(/ height="[\d.]+ex"/, ` height="${Math.round(height)}"`)
    .replace(/ style="[^"]*"/, "")
    .replaceAll("currentColor", color);
  return `data:image/svg+xml;base64,${btoa(xml)}`;
}
