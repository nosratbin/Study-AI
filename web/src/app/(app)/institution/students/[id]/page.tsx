"use client";

import { useParams, useSearchParams } from "next/navigation";
import { StudentView } from "@/components/staff/student-view";

/** One student's academic record in the institution portal. `?id=` is set when an IccheGhuri admin is viewing. */
export default function InstitutionStudentPage() {
  const { id } = useParams<{ id: string }>();
  const institutionId = useSearchParams().get("id");
  const qs = institutionId ? `?institution_id=${institutionId}` : "";
  return (
    <StudentView key={id} apiPath={`/institution/portal/students/${id}${qs}`} backHref={`/institution${institutionId ? `?id=${institutionId}` : ""}`}
      backLabel="Institution portal" showReviewLink={false} />
  );
}
