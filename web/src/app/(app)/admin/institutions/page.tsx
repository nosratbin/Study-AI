"use client";

import { useState, type CSSProperties } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Building2, CalendarClock, Plus, Repeat, Users } from "lucide-react";
import { Button, Input, LoadError, PageHeader, Select, Spinner } from "@/components/ui";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { taka } from "@/components/billing/plan-cards";
import { InstitutionsNav, kindLabel, LicenseBadge, SeatBar, StatusBadge, day } from "@/components/institutions/shared";
import { Digits } from "@/components/obsidian/digits";
import { InstitutionForm } from "@/components/institutions/institution-form";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/vengeance/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/vengeance/table";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import type { InstitutionAdmin, InstitutionDetail, InstitutionStatus, RevenueOverview } from "@/lib/types";

const delay = (i: number): CSSProperties => ({ animationDelay: `${i * 70}ms` });

export default function InstitutionsPage() {
  const [status, setStatus] = useState<InstitutionStatus | "">("");
  const [q, setQ] = useState("");
  const list = useApi<InstitutionAdmin[]>(`/admin/institutions${status ? `?status=${status}` : ""}`);
  const overview = useApi<RevenueOverview>("/admin/revenue/overview");
  const [creating, setCreating] = useState(false);
  const router = useRouter();
  const o = overview.data;
  const rows = (list.data ?? []).filter((i) => !q.trim() || i.name.toLowerCase().includes(q.trim().toLowerCase()));

  return (
    <div className="space-y-6">
      <PageHeader title="Institutions" subtitle="School, college and university licences: seats, contracts, payments and renewals.">
        <Button onClick={() => setCreating(true)} className="self-start sm:self-auto"><Plus className="size-4" aria-hidden /> Register institution</Button>
      </PageHeader>
      <InstitutionsNav />

      <section aria-label="Key numbers" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Kpi i={0} icon={Building2} label="Licensed institutions" value={o?.institutions_active}
          note={o ? `${o.partners_active} active partner${o.partners_active === 1 ? "" : "s"}` : ""} />
        <Kpi i={1} icon={Users} label="Seats in use" value={o?.seats_used} note={o ? `of ${o.licensed_seats} licensed` : ""} />
        <Kpi i={2} icon={Repeat} label="Institution MRR" value={o?.institution_mrr} money
          note={o ? `${taka(o.institution_revenue_30d)} paid in 30 days` : ""} />
        <Kpi i={3} icon={CalendarClock} label="Need attention" value={o ? o.licenses_unpaid + o.licenses_expiring_30d : undefined}
          note={o ? `${o.licenses_unpaid} unpaid · ${o.licenses_expiring_30d} ending in 30 days` : ""} />
      </section>

      <Card className="animate-enter shadow-card" style={delay(4)}>
        <CardHeader>
          <CardTitle as="h2">All institutions</CardTitle>
          <CardDescription>Students only get the licence plan while the institution is verified and a licence is running.</CardDescription>
          <CardAction className="flex gap-2">
            <Input aria-label="Search institutions" placeholder="Search" value={q} onChange={(e) => setQ(e.target.value)} className="h-9 w-40" />
            <Select aria-label="Filter by status" value={status} onChange={(e) => setStatus(e.target.value as InstitutionStatus | "")} className="h-9 w-36">
              <option value="">All</option>
              <option value="verified">Verified</option>
              <option value="pending">Pending</option>
              <option value="suspended">Suspended</option>
            </Select>
          </CardAction>
        </CardHeader>
        <CardContent>
          {list.error ? (
            <LoadError message={list.error.message} onRetry={list.reload} />
          ) : !list.data ? (
            <Spinner />
          ) : rows.length === 0 ? (
            <div className="rounded-xl border border-dashed border-line p-8 text-center">
              <Building2 className="mx-auto size-6 text-muted" aria-hidden />
              <p className="mt-2 font-medium">No institutions {status || q ? "match" : "yet"}</p>
              <p className="text-sm text-muted">Register a school or university to sell it a licence.</p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Institution</TableHead>
                  <TableHead className="hidden md:table-cell">Status</TableHead>
                  <TableHead>Licence</TableHead>
                  <TableHead className="hidden sm:table-cell">Seats</TableHead>
                  <TableHead className="hidden lg:table-cell text-right">Contract</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {rows.map((i) => (
                  <TableRow key={i.id} className="cursor-pointer" onClick={() => router.push(`/admin/institutions/${i.id}`)}>
                    <TableCell>
                      <Link href={`/admin/institutions/${i.id}`} className="font-medium text-ink hover:underline" onClick={(e) => e.stopPropagation()}>{i.name}</Link>
                      <span className="block text-xs text-muted">{kindLabel(i.kind)}{i.district ? ` · ${i.district}` : ""} · {i.staff} staff</span>
                    </TableCell>
                    <TableCell className="hidden md:table-cell"><StatusBadge status={i.status} /></TableCell>
                    <TableCell>
                      {i.license ? (
                        <div className="space-y-1">
                          <LicenseBadge license={i.license} />
                          <span className="block text-xs text-muted">{i.license.plan_name} · until {day(i.license.ends_on)}</span>
                        </div>
                      ) : <span className="text-sm text-muted">No licence running</span>}
                    </TableCell>
                    <TableCell className="hidden sm:table-cell">
                      {i.license ? <SeatBar used={i.students} seats={i.license.seats} /> : <span className="text-sm text-muted">{i.students} students</span>}
                    </TableCell>
                    <TableCell className="hidden text-right lg:table-cell">
                      {i.license ? (
                        <>
                          <span className="tabular-nums">{taka(i.license.amount)}</span>
                          <span className={`block text-xs ${i.license.paid_at ? "text-success" : "text-muted"}`}>{i.license.paid_at ? "Paid" : "Awaiting payment"}</span>
                        </>
                      ) : "—"}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {creating && (
        <CreateDialog onClose={() => setCreating(false)} onSaved={(d) => { setCreating(false); router.push(`/admin/institutions/${d.id}`); }} />
      )}
    </div>
  );
}

function Kpi({ i, icon: Icon, label, value, note, money }: { i: number; icon: typeof Building2; label: string; value: number | undefined; note: string; money?: boolean }) {
  return (
    <Card size="compact" className="animate-enter shadow-card" style={delay(i)}>
      <CardContent className="space-y-1.5">
        <Icon className="size-4 text-brand-500" aria-hidden />
        <p className="text-2xl font-semibold tracking-tight tabular-nums">
          {value === undefined ? "—" : <>{money && "৳"}<Digits value={value} delay={i * 70} /></>}
        </p>
        <p className="text-sm font-medium text-ink">{label}</p>
        <p className="text-xs text-muted">{note}</p>
      </CardContent>
    </Card>
  );
}

function CreateDialog({ onClose, onSaved }: { onClose: () => void; onSaved: (d: InstitutionDetail) => void }) {
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  async function save(body: Record<string, unknown>) {
    setSaving(true);
    setError(null);
    setErrors({});
    try {
      onSaved(await api<InstitutionDetail>("/admin/institutions", { method: "POST", body: { ...body, status: "pending" } }));
    } catch (e) {
      if (e instanceof ApiError) {
        setErrors(e.fieldErrors());
        setError(e.message);
      } else setError("Could not save.");
    } finally {
      setSaving(false);
    }
  }
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>Register an institution</DialogTitle>
          <DialogDescription>It starts as pending. Verify it once you&apos;ve checked it&apos;s real, then add a licence and its admins.</DialogDescription>
        </DialogHeader>
        <InstitutionForm onSubmit={save} saving={saving} errors={errors} error={error} submitLabel="Register" />
      </DialogContent>
    </Dialog>
  );
}
