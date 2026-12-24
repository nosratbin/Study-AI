import Link from "next/link";
import { Alert, PageHeader } from "@/components/ui";
import { ApiError } from "@/lib/api";

/** True when the backend refused a teacher route because the account is not verified yet (403 `teacher_not_verified`). */
export function isNotVerified(e: unknown) {
  return e instanceof ApiError && e.code === "teacher_not_verified";
}

/** Shown instead of a Retry button: retrying cannot succeed until an admin verifies the account. */
export function NotVerifiedNotice({ title }: { title: string }) {
  return (
    <div className="space-y-6 animate-fade-up">
      <PageHeader title={title} />
      <Alert tone="info">
        <span>
          We need to confirm that you teach first. Until then you can&apos;t see student records, author courses or review projects.{" "}
          <Link href="/teach" className="font-semibold underline">Apply or check your application</Link>
        </span>
      </Alert>
    </div>
  );
}
