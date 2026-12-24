import { describe, expect, it } from "vitest";
import { topicLabel, withoutTitle } from "./topics";

describe("topicLabel", () => {
  it("never shows a raw tag", () => {
    expect(topicLabel("ai_fundamentals")).toBe("AI Fundamentals");
    expect(topicLabel("computer_vision")).toBe("Computer vision");
  });
});

describe("withoutTitle", () => {
  it("drops only a first heading that repeats the title", () => {
    expect(withoutTitle("# Loops\n\nText\n\n## Loops", "loops")).toBe("Text\n\n## Loops");
    expect(withoutTitle("## Why C++ #\r\nText", "Why C++")).toBe("Text");
    expect(withoutTitle("# Loops and more\nText", "Loops")).toBe("# Loops and more\nText");
    expect(withoutTitle("Text first\n# Loops", "Loops")).toBe("Text first\n# Loops");
  });
});
