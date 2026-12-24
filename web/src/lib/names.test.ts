import { expect, test } from "vitest";
import { givenName } from "./names";

test.each([
  ["Md. Karim Hasan", "Karim"],
  ["Prof. Dr. Nusrat Jahan", "Nusrat"],
  ["Ayesha Rahman", "Ayesha"],
  ["Md.", "Md."],
  ["  Mim ", "Mim"],
  ["", ""],
  [null, ""],
])("givenName(%j) is %j", (full, given) => {
  expect(givenName(full)).toBe(given);
});
