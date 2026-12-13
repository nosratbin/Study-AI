"use client";

import { useParams } from "next/navigation";
import { StudentView } from "@/components/staff/student-view";

export default function StudentDetailPage() {
  const { id } = useParams<{ id: string }>();
  // Keyed by id so a back/forward between students never shows the previous record.
  return <StudentView key={id} apiPath={`/teacher/students/${id}`} backHref="/teacher/students" backLabel="All students" />;
}
