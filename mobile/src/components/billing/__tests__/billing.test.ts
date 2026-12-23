import type { BillingMe, Plan } from "@/lib/types";
import { buyablePlans, buyVerb, periodLabel, taka, yearlySaving } from "../billing";

const plan = (slug: string, m: number, y: number, extra: Partial<Plan> = {}): Plan => ({
  id: slug, slug, name: slug.toUpperCase(), tagline: "", price_monthly: m, price_yearly: y, currency: "BDT", features: [], limits: {}, contact_sales: false, highlight: false, ...extra,
});
const free = plan("free", 0, 0);
const plus = plan("plus", 199, 1990);
const pro = plan("pro", 399, 0);
const inst = plan("institution", 100, 1000, { contact_sales: true });

it("only offers paid plans that have a price for the period", () => {
  expect(buyablePlans([free, plus, pro, inst], "monthly").map((p) => p.slug)).toEqual(["plus", "pro"]);
  expect(buyablePlans([free, plus, pro, inst], "yearly").map((p) => p.slug)).toEqual(["plus"]);
});

it("works out the yearly saving, and none when there is nothing to compare", () => {
  expect(yearlySaving([free, plus])).toBe(17);
  expect(yearlySaving([])).toBe(0);
});

it("names the action: get, renew or switch", () => {
  const me = (p: Plan, subscribed: boolean) => ({ plan: p, subscription: subscribed ? {} : null }) as BillingMe;
  expect(buyVerb(me(free, false), plus)).toBe("Get PLUS");
  expect(buyVerb(me(plus, true), plus)).toBe("Renew");
  expect(buyVerb(me(plus, true), pro)).toBe("Switch to PRO");
});

it("formats amounts and periods", () => {
  expect(taka(1990)).toBe("৳1,990");
  expect([periodLabel("monthly"), periodLabel("yearly"), periodLabel(null)]).toEqual(["1 month", "1 year", "one-off"]);
});
