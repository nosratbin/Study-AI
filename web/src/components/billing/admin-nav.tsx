"use client";

import { usePathname, useRouter } from "next/navigation";
import { BarChart3, Bot, ClipboardCheck, FileSpreadsheet, Package, Receipt, Sparkles, TicketPercent, Users } from "lucide-react";
import { Tabs, TabsList, TabsTrigger } from "@/components/beui/tabs";

const LINKS = [
  { href: "/admin/billing", label: "Overview", icon: BarChart3 },
  { href: "/admin/billing/insights", label: "Forecast & insights", icon: Sparkles },
  { href: "/admin/billing/subscriptions", label: "Subscriptions", icon: Users },
  { href: "/admin/billing/ai-costs", label: "AI costs", icon: Bot },
  { href: "/admin/billing/reports", label: "Reports", icon: FileSpreadsheet },
  { href: "/admin/billing/expenses", label: "Expenses", icon: Receipt },
  { href: "/admin/billing/coupons", label: "Coupons & scholarships", icon: TicketPercent },
  { href: "/admin/billing/products", label: "Products", icon: Package },
  { href: "/admin/billing/exams", label: "Exam review", icon: ClipboardCheck },
];

/** Sub-navigation for the Revenue area: BeUI pill tabs whose glide follows the current page. */
export function AdminBillingNav() {
  const pathname = usePathname();
  const router = useRouter();
  const current = [...LINKS].reverse().find((l) => pathname === l.href || pathname.startsWith(`${l.href}/`))?.href ?? LINKS[0].href;
  return (
    <div className="-mx-1 overflow-x-auto px-1 pb-1">
    <Tabs value={current} onValueChange={(v) => router.push(v)} variant="pill" icons="selected">
      <TabsList aria-label="Revenue sections">
        {LINKS.map(({ href, label, icon: Icon }) => (
          <TabsTrigger key={href} value={href} icon={<Icon className="size-4" aria-hidden />}>
            {label}
          </TabsTrigger>
        ))}
      </TabsList>
    </Tabs>
    </div>
  );
}
