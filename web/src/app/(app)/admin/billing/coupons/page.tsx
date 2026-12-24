"use client";

import { useState } from "react";
import { GraduationCap, Plus, TicketPercent } from "lucide-react";
import { Alert, Button, Field, Input, LoadError, PageHeader, Select, Spinner } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { AdminBillingNav } from "@/components/billing/admin-nav";
import { dateFmt, taka } from "@/components/billing/plan-cards";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/vengeance/dialog";
import { Switch } from "@/components/vengeance/switch";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/vengeance/table";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import type { BillingCycle, Coupon, CouponKind, Partner, PlanAdmin, Scholarship } from "@/lib/types";

export default function CouponsPage() {
  const coupons = useApi<Coupon[]>("/admin/coupons");
  const grants = useApi<Scholarship[]>("/admin/scholarships");
  const plans = useApi<PlanAdmin[]>("/admin/plans");
  const [dialog, setDialog] = useState<"coupon" | "scholarship" | null>(null);
  const paid = (plans.data ?? []).filter((p) => p.slug !== "free" && !p.contact_sales);

  return (
    <div className="space-y-6">
      <PageHeader title="Coupons & scholarships" subtitle="Discounts for campaigns, and free sponsored access for students who need it." />
      <AdminBillingNav />

      <Card className="animate-enter shadow-card">
        <CardHeader>
          <CardTitle as="h2" className="flex items-center gap-2"><TicketPercent className="size-4 text-brand-500" aria-hidden /> Coupons</CardTitle>
          <CardDescription>A coupon counts as used only when the payment goes through. Discounts never take a price below ৳10.</CardDescription>
          <CardAction>
            <Button size="sm" variant="secondary" onClick={() => setDialog("coupon")}><Plus className="size-4" aria-hidden /> New coupon</Button>
          </CardAction>
        </CardHeader>
        <CardContent>
          {coupons.error ? (
            <LoadError message={coupons.error.message} onRetry={coupons.reload} />
          ) : !coupons.data ? (
            <Spinner />
          ) : coupons.data.length === 0 ? (
            <p className="rounded-xl border border-dashed border-line p-5 text-center text-sm text-muted">No coupons yet.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Code</TableHead>
                  <TableHead>Discount</TableHead>
                  <TableHead className="hidden md:table-cell">Applies to</TableHead>
                  <TableHead className="hidden lg:table-cell">Valid</TableHead>
                  <TableHead className="text-right">Used</TableHead>
                  <TableHead className="text-right">Given</TableHead>
                  <TableHead>Active</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {coupons.data.map((c) => <CouponRow key={c.id} coupon={c} onChange={coupons.reload} />)}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      <Card className="animate-enter shadow-card [animation-delay:70ms]">
        <CardHeader>
          <CardTitle as="h2" className="flex items-center gap-2"><GraduationCap className="size-4 text-brand-500" aria-hidden /> Scholarships</CardTitle>
          <CardDescription>Sponsored access to a paid plan at no cost to the student. It adds nothing to revenue or MRR.</CardDescription>
          <CardAction>
            <Button size="sm" variant="secondary" onClick={() => setDialog("scholarship")}><Plus className="size-4" aria-hidden /> Grant</Button>
          </CardAction>
        </CardHeader>
        <CardContent>
          {grants.error ? (
            <LoadError message={grants.error.message} onRetry={grants.reload} />
          ) : !grants.data ? (
            <Spinner />
          ) : grants.data.length === 0 ? (
            <p className="rounded-xl border border-dashed border-line p-5 text-center text-sm text-muted">No scholarships granted yet.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Student</TableHead>
                  <TableHead>Plan</TableHead>
                  <TableHead className="hidden md:table-cell">Sponsor</TableHead>
                  <TableHead className="hidden sm:table-cell">Ends</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead><span className="sr-only">Revoke</span></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {grants.data.map((g) => <GrantRow key={g.id} grant={g} onChange={grants.reload} />)}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {dialog === "coupon" && <CouponDialog plans={paid} onClose={() => setDialog(null)} onSaved={() => { setDialog(null); coupons.reload(); }} />}
      {dialog === "scholarship" && <ScholarshipDialog plans={paid} onClose={() => setDialog(null)} onSaved={() => { setDialog(null); grants.reload(); }} />}
    </div>
  );
}

function CouponRow({ coupon: c, onChange }: { coupon: Coupon; onChange: () => void }) {
  const [active, setActive] = useState(c.is_active);
  const [error, setError] = useState<string | null>(null);
  async function toggle(v: boolean) {
    setActive(v);
    setError(null);
    try {
      await api(`/admin/coupons/${c.id}`, { method: "PATCH", body: { is_active: v } });
      onChange();
    } catch (e) {
      setActive(!v);
      setError(e instanceof ApiError ? e.message : "Could not change the coupon.");
    }
  }
  const valid = c.starts_at || c.ends_at
    ? `${c.starts_at ? dateFmt.format(new Date(c.starts_at)) : "Now"} – ${c.ends_at ? dateFmt.format(new Date(c.ends_at)) : "no end"}`
    : "Always";
  return (
    <TableRow>
      <TableCell>
        <span className="font-mono font-semibold text-ink">{c.code}</span>
        {c.description && <span className="block text-xs text-muted">{c.description}</span>}
      </TableCell>
      <TableCell className="tabular-nums">{c.kind === "percent" ? `${c.value}%` : taka(c.value)}</TableCell>
      <TableCell className="hidden text-muted md:table-cell">
        {c.plan_slugs.length ? c.plan_slugs.join(", ") : "All paid plans"}{c.cycles.length === 1 ? ` · ${c.cycles[0]}` : ""}
      </TableCell>
      <TableCell className="hidden text-muted lg:table-cell">{valid}</TableCell>
      <TableCell className="text-right tabular-nums">{c.redemptions}{c.max_redemptions ? ` / ${c.max_redemptions}` : ""}</TableCell>
      <TableCell className="text-right tabular-nums">{taka(c.discount_total)}</TableCell>
      <TableCell>
        <Switch checked={active} onCheckedChange={toggle} aria-label={`${c.code} active`} />
        {error && <p role="alert" className="mt-1 text-xs whitespace-normal text-danger">{error}</p>}
      </TableCell>
    </TableRow>
  );
}

function GrantRow({ grant: g, onChange }: { grant: Scholarship; onChange: () => void }) {
  const [busy, setBusy] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function revoke() {
    setBusy(true);
    setError(null);
    try {
      await api(`/admin/scholarships/${g.id}/revoke`, { method: "POST" });
      onChange();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not revoke the scholarship.");
    } finally {
      setBusy(false);
      setConfirm(false);
    }
  }
  const tone = g.status === "active" ? "success" : g.status === "revoked" ? "danger" : "neutral";
  return (
    <TableRow>
      <TableCell>
        <span className="block font-medium text-ink">{g.student_name}</span>
        <span className="block text-xs text-muted">{g.student_email}</span>
      </TableCell>
      <TableCell>{g.plan_name} <span className="text-muted">· {g.months} mo</span></TableCell>
      <TableCell className="hidden text-muted md:table-cell">{g.sponsor ?? "—"}</TableCell>
      <TableCell className="hidden whitespace-nowrap sm:table-cell">{g.ends_at ? dateFmt.format(new Date(g.ends_at)) : "—"}</TableCell>
      <TableCell><AnimatedBadge size="sm" status={tone} pulse={false}>{g.status[0].toUpperCase() + g.status.slice(1)}</AnimatedBadge></TableCell>
      <TableCell className="text-right whitespace-nowrap">
        {g.status === "active" && (confirm ? (
          <>
            <Button size="sm" variant="danger" loading={busy} onClick={revoke}>Revoke</Button>
            <Button size="sm" variant="ghost" onClick={() => setConfirm(false)}>Keep</Button>
          </>
        ) : (
          <Button size="sm" variant="ghost" onClick={() => setConfirm(true)}>Revoke</Button>
        ))}
        {error && <p role="alert" className="text-xs whitespace-normal text-danger">{error}</p>}
      </TableCell>
    </TableRow>
  );
}

function useSave(path: string, onSaved: () => void) {
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  async function save(body: unknown) {
    setSaving(true);
    setError(null);
    setErrors({});
    try {
      await api(path, { method: "POST", body });
      onSaved();
    } catch (e) {
      if (e instanceof ApiError) {
        setErrors(e.fieldErrors());
        setError(e.message);
      } else setError("Could not save.");
    } finally {
      setSaving(false);
    }
  }
  return { save, errors, error, saving };
}

function CouponDialog({ plans, onClose, onSaved }: { plans: PlanAdmin[]; onClose: () => void; onSaved: () => void }) {
  const [f, setF] = useState({ code: "", description: "", kind: "percent" as CouponKind, value: "20", plans: [] as string[],
    cycle: "" as BillingCycle | "", max: "", perUser: "1", starts: "", ends: "" });
  const { save, errors, error, saving } = useSave("/admin/coupons", onSaved);
  const day = (d: string, end = false) => (d ? `${d}T${end ? "23:59:59" : "00:00:00"}+06:00` : null);
  const togglePlan = (slug: string) => setF({ ...f, plans: f.plans.includes(slug) ? f.plans.filter((s) => s !== slug) : [...f.plans, slug] });

  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>New coupon</DialogTitle>
          <DialogDescription>Students type the code on the billing page. Code, type and amount can&apos;t change later.</DialogDescription>
        </DialogHeader>
        <div className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <div className="grid grid-cols-2 gap-3">
            <Field label="Code" htmlFor="c-code" error={errors.code} hint="Letters, numbers, - and _">
              <Input id="c-code" value={f.code} onChange={(e) => setF({ ...f, code: e.target.value.toUpperCase() })} className="font-mono uppercase" invalid={!!errors.code} />
            </Field>
            <Field label="Description" htmlFor="c-desc" optional>
              <Input id="c-desc" value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} placeholder="e.g. Pohela Boishakh offer" />
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Type" htmlFor="c-kind">
              <Select id="c-kind" value={f.kind} onChange={(e) => setF({ ...f, kind: e.target.value as CouponKind })}>
                <option value="percent">Percent off</option>
                <option value="fixed">Taka off</option>
              </Select>
            </Field>
            <Field label={f.kind === "percent" ? "Percent (max 90)" : "Taka off"} htmlFor="c-value" error={errors.value}>
              <Input id="c-value" inputMode="numeric" value={f.value} onChange={(e) => setF({ ...f, value: e.target.value.replace(/\D/g, "") })} />
            </Field>
          </div>
          <fieldset>
            <legend className="mb-2 text-sm font-medium">Plans <span className="font-normal text-muted">(none ticked = all paid plans)</span></legend>
            <div className="flex flex-wrap gap-2">
              {plans.map((p) => (
                <label key={p.slug} className="flex items-center gap-2 rounded-xl border border-line px-3 py-2 text-sm">
                  <Switch checked={f.plans.includes(p.slug)} onCheckedChange={() => togglePlan(p.slug)} /> {p.name}
                </label>
              ))}
            </div>
          </fieldset>
          <div className="grid grid-cols-3 gap-3">
            <Field label="Billing" htmlFor="c-cycle">
              <Select id="c-cycle" value={f.cycle} onChange={(e) => setF({ ...f, cycle: e.target.value as BillingCycle | "" })}>
                <option value="">Both</option>
                <option value="monthly">Monthly</option>
                <option value="yearly">Yearly</option>
              </Select>
            </Field>
            <Field label="Total uses" htmlFor="c-max" optional>
              <Input id="c-max" inputMode="numeric" value={f.max} onChange={(e) => setF({ ...f, max: e.target.value.replace(/\D/g, "") })} placeholder="No limit" />
            </Field>
            <Field label="Per student" htmlFor="c-per">
              <Input id="c-per" inputMode="numeric" value={f.perUser} onChange={(e) => setF({ ...f, perUser: e.target.value.replace(/\D/g, "") })} />
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Starts" htmlFor="c-start" optional>
              <Input id="c-start" type="date" value={f.starts} onChange={(e) => setF({ ...f, starts: e.target.value })} />
            </Field>
            <Field label="Ends" htmlFor="c-end" optional>
              <Input id="c-end" type="date" value={f.ends} onChange={(e) => setF({ ...f, ends: e.target.value })} />
            </Field>
          </div>
        </div>
        <DialogFooter>
          <Button variant="ghost" onClick={onClose}>Cancel</Button>
          <Button loading={saving} disabled={f.code.length < 3 || !f.value} onClick={() => save({
            code: f.code, description: f.description, kind: f.kind, value: Number(f.value), plan_slugs: f.plans,
            cycles: f.cycle ? [f.cycle] : [], max_redemptions: f.max ? Number(f.max) : null, per_user_limit: Number(f.perUser) || 1,
            starts_at: day(f.starts), ends_at: day(f.ends, true),
          })}>Create coupon</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function ScholarshipDialog({ plans, onClose, onSaved }: { plans: PlanAdmin[]; onClose: () => void; onSaved: () => void }) {
  const [f, setF] = useState({ email: "", plan: plans[0]?.slug ?? "plus", months: "3", sponsor: "", partner: "", note: "" });
  const { save, errors, error, saving } = useSave("/admin/scholarships", onSaved);
  const partners = useApi<Partner[]>("/admin/partners");
  const live = (partners.data ?? []).filter((p) => p.status !== "inactive");
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Grant a scholarship</DialogTitle>
          <DialogDescription>The student gets the plan free for the months you choose and is notified. You can revoke it any time.</DialogDescription>
        </DialogHeader>
        <div className="space-y-4">
          {error && <Alert>{error}</Alert>}
          <Field label="Student email" htmlFor="s-email" error={errors.email}>
            <Input id="s-email" type="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} invalid={!!errors.email} />
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Plan" htmlFor="s-plan">
              <Select id="s-plan" value={f.plan} onChange={(e) => setF({ ...f, plan: e.target.value })}>
                {plans.map((p) => <option key={p.slug} value={p.slug}>{p.name}</option>)}
              </Select>
            </Field>
            <Field label="Months (1–24)" htmlFor="s-months" error={errors.months}>
              <Input id="s-months" inputMode="numeric" value={f.months} onChange={(e) => setF({ ...f, months: e.target.value.replace(/\D/g, "") })} />
            </Field>
          </div>
          {live.length > 0 && (
            <Field label="Sponsoring partner" htmlFor="s-partner" optional hint="Counts towards the partner's scholarships.">
              <Select id="s-partner" value={f.partner} onChange={(e) => setF({ ...f, partner: e.target.value })}>
                <option value="">None</option>
                {live.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </Select>
            </Field>
          )}
          {!f.partner && (
            <Field label="Sponsor" htmlFor="s-sponsor" optional hint="Shown to the student, e.g. an NGO or company.">
              <Input id="s-sponsor" value={f.sponsor} onChange={(e) => setF({ ...f, sponsor: e.target.value })} />
            </Field>
          )}
          <Field label="Internal note" htmlFor="s-note" optional>
            <Input id="s-note" value={f.note} onChange={(e) => setF({ ...f, note: e.target.value })} />
          </Field>
        </div>
        <DialogFooter>
          <Button variant="ghost" onClick={onClose}>Cancel</Button>
          <Button loading={saving} disabled={!f.email.includes("@") || !f.months} onClick={() => save({
            email: f.email, plan_slug: f.plan, months: Number(f.months), sponsor: f.partner ? null : f.sponsor || null, partner_id: f.partner || null, note: f.note || null,
          })}>Grant</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
