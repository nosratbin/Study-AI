"use client";

import { usePathname, useRouter } from "next/navigation";
import { Building2, Handshake } from "lucide-react";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { Tabs, TabsList, TabsTrigger } from "@/components/beui/tabs";
import { INSTITUTION_KINDS, type InstitutionKind, type InstitutionStatus, type License, type LicenseState } from "@/lib/types";

/** "12 Mar 2027" from a YYYY-MM-DD calendar day (licence terms are Bangladesh days). */
export function day(d: string) {
  return new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Dhaka" })
    .format(new Date(`${d}T12:00:00+06:00`));
}

export const kindLabel = (k: InstitutionKind) => INSTITUTION_KINDS.find((x) => x.value === k)?.label ?? k;

export const PAYMENT_METHODS = [
  { value: "bank_transfer", label: "Bank transfer" },
  { value: "cheque", label: "Cheque" },
  { value: "bkash", label: "bKash" },
  { value: "nagad", label: "Nagad" },
  { value: "cash", label: "Cash" },
  { value: "test", label: "Test payment (no money)" },
] as const;

export const methodLabel = (m: string | null) => PAYMENT_METHODS.find((x) => x.value === m)?.label ?? m ?? "—";

const STATE: Record<LicenseState, { label: string; tone: "success" | "info" | "neutral" | "danger" }> = {
  active: { label: "Active", tone: "success" },
  scheduled: { label: "Scheduled", tone: "info" },
  expired: { label: "Expired", tone: "neutral" },
  canceled: { label: "Canceled", tone: "danger" },
};

export function LicenseBadge({ license: l }: { license: License }) {
  const soon = l.state === "active" && l.days_left <= 30;
  const s = soon ? { label: `Ends in ${l.days_left} day${l.days_left === 1 ? "" : "s"}`, tone: "warning" as const } : STATE[l.state];
  return <AnimatedBadge size="sm" status={s.tone} pulse={false}>{s.label}</AnimatedBadge>;
}

const STATUS: Record<InstitutionStatus, { label: string; tone: "success" | "warning" | "danger" }> = {
  verified: { label: "Verified", tone: "success" },
  pending: { label: "Pending check", tone: "warning" },
  suspended: { label: "Suspended", tone: "danger" },
};

export function StatusBadge({ status }: { status: InstitutionStatus }) {
  return <AnimatedBadge size="sm" status={STATUS[status].tone} pulse={false}>{STATUS[status].label}</AnimatedBadge>;
}

/** Seats used out of seats bought, as a thin bar. */
export function SeatBar({ used, seats }: { used: number; seats: number }) {
  const pct = seats ? Math.min(100, Math.round((100 * used) / seats)) : 0;
  return (
    <div className="min-w-24">
      <p className="text-sm tabular-nums"><span className="font-medium text-ink">{used}</span><span className="text-muted"> / {seats}</span></p>
      <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-muted-bg" role="meter" aria-valuemin={0} aria-valuemax={seats} aria-valuenow={used} aria-label="Seats used">
        <div className={`h-full rounded-full ${pct >= 90 ? "bg-amber-500" : "bg-brand-500"}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

const LINKS = [
  { href: "/admin/institutions", label: "Institutions", icon: Building2 },
  { href: "/admin/partners", label: "Partners", icon: Handshake },
];

/** Sub-navigation for institutional sales: BeUI pill tabs. */
export function InstitutionsNav() {
  const pathname = usePathname();
  const router = useRouter();
  const current = LINKS.find((l) => pathname === l.href || pathname.startsWith(`${l.href}/`))?.href ?? LINKS[0].href;
  return (
    <Tabs value={current} onValueChange={(v) => router.push(v)} variant="pill" icons="selected">
      <TabsList aria-label="Institutional business">
        {LINKS.map(({ href, label, icon: Icon }) => (
          <TabsTrigger key={href} value={href} icon={<Icon className="size-4" aria-hidden />}>{label}</TabsTrigger>
        ))}
      </TabsList>
    </Tabs>
  );
}
