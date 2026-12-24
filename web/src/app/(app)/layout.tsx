import type { Metadata } from "next";
import { Suspense } from "react";
import { AppShell, RequireAuth } from "@/components/layout/app-shell";
import { Spinner } from "@/components/ui";

// AppShell renders the <title>. Without this the root default is a second one, and the browser shows whichever comes first.
export const metadata: Metadata = { title: null };

// AppShell reads usePathname(), and pages read useParams()/useSearchParams(); with cacheComponents those
// suspend during prerendering for dynamic routes, so the whole authenticated area renders behind one boundary.
export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense fallback={<Spinner />}>
      <RequireAuth>
        <AppShell>{children}</AppShell>
      </RequireAuth>
    </Suspense>
  );
}
