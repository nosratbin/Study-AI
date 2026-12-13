import type { Metadata } from "next";
import { ShieldCheck } from "lucide-react";
import TextAnimation from "@/components/vengeance/staggerText";
import { PublicPricing } from "@/components/billing/public-pricing";

export const metadata: Metadata = { title: "Pricing" };

const PROMISES = [
  "Courses, assessments, the Study Planner, MindCare and the Skill Passport stay free.",
  "We never sell student data. Payment records are kept apart from learning records.",
  "No automatic charges: you pay for a month or a year, and renew only if you want to.",
  "Students under 18 need a parent or guardian's consent before buying a plan.",
];

export default function PricingPage() {
  return (
    <>
      <header className="mx-auto max-w-6xl px-4 pt-16 pb-10 text-center sm:px-6 lg:pt-24">
        <h1 className="mx-auto max-w-3xl text-4xl font-semibold leading-[1.06] tracking-[-0.03em] text-balance sm:text-5xl">
          <TextAnimation>Quality AI learning,</TextAnimation>{" "}
          <span className="text-brand-600">
            <TextAnimation delay={0.15}>priced for Bangladesh</TextAnimation>
          </span>
        </h1>
        <p className="mx-auto mt-5 max-w-2xl text-lg leading-relaxed text-muted animate-rise [animation-delay:160ms]">
          Start free and stay free as long as you like. Upgrade for more AI Tutor time and the premium tools as they arrive.
        </p>
      </header>

      <div className="mx-auto max-w-6xl px-4 pb-12 sm:px-6">
        <PublicPricing />
      </div>

      <section aria-labelledby="promise" className="mx-auto max-w-6xl px-4 pb-20 sm:px-6 lg:pb-28">
        <div className="rounded-2xl border border-line bg-card p-6 shadow-card sm:p-8">
          <h2 id="promise" className="flex items-center gap-2 font-semibold">
            <ShieldCheck className="size-5 text-brand-500" aria-hidden /> Our promise
          </h2>
          <ul className="mt-4 grid gap-3 text-sm text-muted sm:grid-cols-2">
            {PROMISES.map((p) => (
              <li key={p} className="flex gap-2"><span className="mt-2 size-1.5 shrink-0 rounded-full bg-brand-500" aria-hidden />{p}</li>
            ))}
          </ul>
        </div>
      </section>
    </>
  );
}
