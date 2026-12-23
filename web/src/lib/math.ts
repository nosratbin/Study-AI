/**
 * Prepares Markdown for remark-math, which treats every pair of dollars as a formula: "from $5 to $10" would become one.
 * Formulas are $…$ (no space inside the dollars, no digit after the last one), $$…$$, \(…\) and \[…\]. Every other dollar
 * is escaped. Code is left alone. Same rules as mobile/src/components/learn/math.ts.
 */
const CODE = /^ {0,3}(`{3,}|~{3,})[^\n]*\n[\s\S]*?(?:^ {0,3}\1[`~]*[ \t]*$|$(?![\s\S]))|(`+)(?!`)[\s\S]*?[^`]\2(?!`)/gm;
const DISPLAY = /^([ \t>]*)(?:\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\])[ \t]*$/gm;
const DOLLARS = /\\[\s\S]|\$\$[\s\S]*?\$\$|\$(?=[^\s$])(?:\\[\s\S]|[^\\$\n])*?(?<!\s)\$(?!\d)|\$/g;

function prepare(text: string): string {
  return text
    .replace(DISPLAY, (_, indent: string, a?: string, b?: string) => {
      const lines = (a ?? b ?? "")
        .split("\n")
        .map((l) => l.replace(/^[ \t>]+/, "").trimEnd())
        .filter(Boolean);
      return ["$$", ...lines, "$$"].map((l) => indent + l).join("\n");
    })
    .replace(/\\\(([^\n]+?)\\\)/g, (_, tex: string) => `$${tex.trim()}$`)
    .replace(DOLLARS, (m) => (m === "$" ? "\\$" : m));
}

export function prepareMath(md: string): string {
  if (!/\$|\\[([]/.test(md)) return md;
  let out = "";
  let last = 0;
  for (const m of md.matchAll(CODE)) {
    out += prepare(md.slice(last, m.index)) + m[0];
    last = m.index + m[0].length;
  }
  return out + prepare(md.slice(last));
}
