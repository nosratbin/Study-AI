import { renderToStaticMarkup } from "react-dom/server";
import { expect, it } from "vitest";
import { CodeText } from "./code-text";

const html = (children: string) => renderToStaticMarkup(CodeText({ children })).replace(/ class="[^"]*"/g, "");

it("shows fenced and inline code, and leaves the rest as written", () => {
  expect(html("Prints?\n\n```python\nif x:\n    y()\n```")).toBe("Prints?<code>if x:\n    y()</code>");
  expect(html("`7 // 2` is `3`")).toBe("<code>7 // 2</code> is <code>3</code>");
  expect(html("2 ** 3 ** 2, __init__, a ` b, <b>")).toBe("2 ** 3 ** 2, __init__, a ` b, &lt;b&gt;");
});
