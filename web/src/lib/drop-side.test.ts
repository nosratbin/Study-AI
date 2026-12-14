import { describe, expect, it } from "vitest";
import { pickSide } from "./drop-side";

// A 400px chat box on a phone; the window itself has plenty of room below it.
const chatBox = { top: 0, bottom: 400 };

describe("pickSide", () => {
  it("opens upward when the clipping box has no room below (the tutor language picker)", () => {
    expect(pickSide({ top: 330, bottom: 370 }, chatBox, 200)).toBe("top");
  });

  it("opens downward when the panel fits below", () => {
    expect(pickSide({ top: 20, bottom: 60 }, chatBox, 200)).toBe("bottom");
  });

  it("stays downward when neither side fits but below has more room", () => {
    expect(pickSide({ top: 100, bottom: 140 }, chatBox, 300)).toBe("bottom");
  });
});
