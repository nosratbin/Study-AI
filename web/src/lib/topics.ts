/** Assessment topics as people read them. Same names as TOPIC_LABELS in backend/app/services/assessment.py. */
const TOPIC_LABELS: Record<string, string> = {
  programming: "Programming & Python",
  python: "Python",
  ai_fundamentals: "AI Fundamentals",
  machine_learning: "Machine Learning",
  deep_learning: "Deep Learning",
  data: "Data & Statistics",
  ethics: "Responsible AI",
  web_development: "Web Development",
};

export const topicLabel = (tag: string) => TOPIC_LABELS[tag] ?? tag.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());

/** Lesson files open with the lesson's title, which the page already shows as its heading. */
export function withoutTitle(markdown: string, title: string): string {
  const m = /^\s*#{1,2}[ \t]+(.+?)[ \t]*#*[ \t]*(?:\r?\n|$)/.exec(markdown);
  return m && m[1].trim().toLowerCase() === title.trim().toLowerCase() ? markdown.slice(m[0].length).trimStart() : markdown;
}
