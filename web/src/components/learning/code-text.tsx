const CODE = /\n*```[^\n`]*\n([\s\S]*?)\n?```\n*|`([^`\n]+)`/;

/** Plain text whose `code` and ```fenced``` parts look like code. Quiz questions and options use this instead of
 *  Markdown, which would turn an answer like `2 ** 3 ** 2` or `__init__` into bold. All of it is phrasing content,
 *  so it is valid inside a heading, legend or label. */
export function CodeText({ children }: { children: string }) {
  // split() with two groups gives [text, block, inline, text, block, inline, …].
  return children.split(CODE).map((part, i) => {
    if (!part) return null;
    if (i % 3 === 0) return part;
    return i % 3 === 1 ? (
      <code key={i} className="my-3 block overflow-x-auto rounded-xl bg-[#0f172a] p-4 font-mono text-[13px] font-normal leading-6 whitespace-pre text-slate-100">{part}</code>
    ) : (
      <code key={i} className="rounded-md bg-ink/10 px-1.5 py-0.5 font-mono text-[0.9em]">{part}</code>
    );
  });
}
