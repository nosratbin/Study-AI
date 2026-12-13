"use client";

import Link from "next/link";
import { Award, GraduationCap } from "lucide-react";
import { Badge, Card, EmptyState, LoadError, PageHeader, Progress, Spinner } from "@/components/ui";
import { AccessNote, CompetencyBadges } from "@/components/academies/commerce";
import { useApi } from "@/lib/use-api";
import type { AcademyCard } from "@/lib/types";

export default function AcademiesPage() {
  const { data, error, reload } = useApi<AcademyCard[]>("/academies");
  if (error) return <LoadError message={error.message} onRetry={reload} />;
  if (!data) return <Spinner label="Loading academies…" />;

  return (
    <div className="space-y-6 animate-fade-up">
      <PageHeader
        title="Learning academies"
        subtitle="Guided paths through our courses, from Understand to Apply to Create (UNESCO's AI competency levels). Every lesson stays free; an academy adds a capstone project, a final exam and an academy certificate."
      />
      {data.length ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {data.map((a) => (
            <Card key={a.slug} as="article" className="group relative flex flex-col transition-shadow hover:shadow-md has-[a:focus-visible]:ring-2 has-[a:focus-visible]:ring-brand-500">
              <div className="flex items-start justify-between gap-2">
                <h2 className="font-semibold leading-snug">
                  <Link href={`/academies/${a.slug}`} className="after:absolute after:inset-0 after:rounded-card focus-visible:outline-none group-hover:text-brand-600">
                    {a.name}
                  </Link>
                </h2>
                {a.certificate_code ? (
                  <Badge tone="success">
                    <Award className="size-3.5" aria-hidden /> Certified
                  </Badge>
                ) : (
                  a.coming_soon && <Badge>Coming soon</Badge>
                )}
              </div>
              <p className="mt-1.5 flex-1 text-sm text-muted">{a.summary}</p>
              <div className="mt-3">
                <CompetencyBadges levels={a.competencies} />
              </div>
              {!a.coming_soon && (
                <div className="mt-4 space-y-1.5">
                  <div className="flex justify-between text-xs text-muted">
                    <span>
                      {a.available_count} of {a.course_count} courses open
                    </span>
                    <span className="font-medium text-ink">{a.percent}%</span>
                  </div>
                  <Progress value={a.percent} label={`${a.name} progress`} />
                </div>
              )}
              <div className="mt-4 min-h-6">{!a.coming_soon && <AccessNote access={a.access} />}</div>
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState icon={<GraduationCap className="size-7" />} title="No academies yet" />
      )}
    </div>
  );
}
