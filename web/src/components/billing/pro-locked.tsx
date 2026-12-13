import { Compass } from "lucide-react";
import { ButtonLink, EmptyState, PageHeader } from "@/components/ui";

/** Shown when a Student Pro feature answers 403 plan_required. */
export function ProLocked({ title }: { title: string }) {
  return (
    <div className="space-y-6 animate-fade-up">
      <PageHeader title={title} />
      <EmptyState icon={<Compass className="size-7" />} title="Part of Student Pro">
        <p>The AI learning coach, mock interviews and detailed project feedback come with Student Pro.</p>
        <ButtonLink href="/billing" className="mt-4">See plans</ButtonLink>
      </EmptyState>
    </div>
  );
}
