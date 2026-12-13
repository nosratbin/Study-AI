"use client";

import { useState } from "react";
import { Handshake, Plus } from "lucide-react";
import { Alert, Button, Field, Input, LoadError, PageHeader, Select, Spinner, Textarea } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { taka } from "@/components/billing/plan-cards";
import { day, InstitutionsNav } from "@/components/institutions/shared";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/vengeance/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/vengeance/table";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { PARTNER_KINDS, type InstitutionAdmin, type Partner, type PartnerKind, type PartnerStatus } from "@/lib/types";

const STATUS: Record<PartnerStatus, { label: string; tone: "success" | "info" | "neutral" }> = {
  active: { label: "Active", tone: "success" },
  prospect: { label: "Prospect", tone: "info" },
  inactive: { label: "Inactive", tone: "neutral" },
};

const kindLabel = (k: PartnerKind) => PARTNER_KINDS.find((x) => x.value === k)?.label ?? k;

export default function PartnersPage() {
  const partners = useApi<Partner[]>("/admin/partners");
  const institutions = useApi<InstitutionAdmin[]>("/admin/institutions");
  const [editing, setEditing] = useState<Partner | "new" | null>(null);
  const active = (partners.data ?? []).filter((p) => p.status === "active");
  const pledged = active.reduce((s, p) => s + p.committed_amount, 0);

  return (
    <div className="space-y-6">
      <PageHeader title="Partners" subtitle="Corporate sponsors, NGOs, government and educational partners, and the scholarships they fund." />
      <InstitutionsNav />

      <Card className="animate-enter shadow-card">
        <CardHeader>
          <CardTitle as="h2" className="flex items-center gap-2"><Handshake className="size-4 text-brand-500" aria-hidden /> All partners</CardTitle>
          <CardDescription>
            {active.length ? `${active.length} active, ${taka(pledged)} pledged. ` : ""}
            Pledges aren&apos;t revenue. Grant sponsored scholarships under a partner in Revenue › Coupons &amp; scholarships.
          </CardDescription>
          <CardAction>
            <Button size="sm" variant="secondary" onClick={() => setEditing("new")}><Plus className="size-4" aria-hidden /> Add partner</Button>
          </CardAction>
        </CardHeader>
        <CardContent>
          {partners.error ? (
            <LoadError message={partners.error.message} onRetry={partners.reload} />
          ) : !partners.data ? (
            <Spinner />
          ) : partners.data.length === 0 ? (
            <p className="rounded-xl border border-dashed border-line p-5 text-center text-sm text-muted">No partners yet.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Partner</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="hidden md:table-cell">Agreement</TableHead>
                  <TableHead className="hidden sm:table-cell text-right">Pledged</TableHead>
                  <TableHead className="text-right">Scholarships</TableHead>
                  <TableHead><span className="sr-only">Edit</span></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {partners.data.map((p) => (
                  <TableRow key={p.id}>
                    <TableCell>
                      <span className="block font-medium text-ink">{p.name}</span>
                      <span className="block text-xs text-muted">{kindLabel(p.kind)}{p.institution_name ? ` · ${p.institution_name}` : ""}{p.contact_name ? ` · ${p.contact_name}` : ""}</span>
                    </TableCell>
                    <TableCell><AnimatedBadge size="sm" status={STATUS[p.status].tone} pulse={false}>{STATUS[p.status].label}</AnimatedBadge></TableCell>
                    <TableCell className="hidden text-sm text-muted md:table-cell">
                      {p.agreement_start || p.agreement_end ? `${p.agreement_start ? day(p.agreement_start) : "—"} – ${p.agreement_end ? day(p.agreement_end) : "open"}` : "—"}
                    </TableCell>
                    <TableCell className="hidden text-right tabular-nums sm:table-cell">{p.committed_amount ? taka(p.committed_amount) : "—"}</TableCell>
                    <TableCell className="text-right tabular-nums">
                      {p.scholarships}{p.scholarships_active ? <span className="block text-xs text-success">{p.scholarships_active} active</span> : null}
                    </TableCell>
                    <TableCell className="text-right"><Button size="sm" variant="ghost" onClick={() => setEditing(p)}>Edit</Button></TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {editing && (
        <PartnerDialog partner={editing === "new" ? null : editing} institutions={institutions.data ?? []}
          onClose={() => setEditing(null)} onSaved={() => { setEditing(null); partners.reload(); }} />
      )}
    </div>
  );
}

function PartnerDialog({ partner: p, institutions, onClose, onSaved }: {
  partner: Partner | null; institutions: InstitutionAdmin[]; onClose: () => void; onSaved: () => void;
}) {
  const [f, setF] = useState({
    name: p?.name ?? "", kind: (p?.kind ?? "corporate") as PartnerKind, status: (p?.status ?? "prospect") as PartnerStatus,
    contact_name: p?.contact_name ?? "", contact_email: p?.contact_email ?? "", website: p?.website ?? "",
    agreement_start: p?.agreement_start ?? "", agreement_end: p?.agreement_end ?? "", committed_amount: p ? String(p.committed_amount) : "0",
    notes: p?.notes ?? "", institution_id: p?.institution_id ?? "",
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  const nul = (v: string) => v.trim() || null;

  async function run(fn: () => Promise<unknown>) {
    setSaving(true);
    setError(null);
    setErrors({});
    try {
      await fn();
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
  const body = () => ({
    name: f.name, kind: f.kind, status: f.status, contact_name: nul(f.contact_name), contact_email: nul(f.contact_email),
    website: nul(f.website), agreement_start: nul(f.agreement_start), agreement_end: nul(f.agreement_end),
    committed_amount: Number(f.committed_amount || 0), notes: nul(f.notes), institution_id: f.kind === "institution" ? nul(f.institution_id) : null,
  });

  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>{p ? `Edit ${p.name}` : "Add partner"}</DialogTitle>
          <DialogDescription>Who they are, what you agreed and what they pledged.</DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={(e) => {
          e.preventDefault();
          run(() => api(p ? `/admin/partners/${p.id}` : "/admin/partners", { method: p ? "PATCH" : "POST", body: body() }));
        }}>
          {error && <Alert>{error}</Alert>}
          <Field label="Name" htmlFor="pt-name" error={errors.name}><Input id="pt-name" value={f.name} onChange={set("name")} required invalid={!!errors.name} /></Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Type" htmlFor="pt-kind">
              <Select id="pt-kind" value={f.kind} onChange={set("kind")}>{PARTNER_KINDS.map((k) => <option key={k.value} value={k.value}>{k.label}</option>)}</Select>
            </Field>
            <Field label="Status" htmlFor="pt-status">
              <Select id="pt-status" value={f.status} onChange={set("status")}>
                <option value="prospect">Prospect</option>
                <option value="active">Active</option>
                <option value="inactive">Inactive</option>
              </Select>
            </Field>
          </div>
          {f.kind === "institution" && (
            <Field label="Linked institution" htmlFor="pt-inst" optional>
              <Select id="pt-inst" value={f.institution_id} onChange={set("institution_id")}>
                <option value="">None</option>
                {institutions.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
              </Select>
            </Field>
          )}
          <div className="grid gap-3 sm:grid-cols-3">
            <Field label="Contact" htmlFor="pt-cname" optional><Input id="pt-cname" value={f.contact_name} onChange={set("contact_name")} /></Field>
            <Field label="Email" htmlFor="pt-cemail" optional error={errors.contact_email}><Input id="pt-cemail" type="email" value={f.contact_email} onChange={set("contact_email")} /></Field>
            <Field label="Website" htmlFor="pt-web" optional error={errors.website}><Input id="pt-web" value={f.website} onChange={set("website")} placeholder="https://" /></Field>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <Field label="Agreement from" htmlFor="pt-start" optional><Input id="pt-start" type="date" value={f.agreement_start} onChange={set("agreement_start")} /></Field>
            <Field label="Until" htmlFor="pt-end" optional error={errors.agreement_end}><Input id="pt-end" type="date" value={f.agreement_end} onChange={set("agreement_end")} /></Field>
            <Field label="Pledged (৳)" htmlFor="pt-amount" error={errors.committed_amount}>
              <Input id="pt-amount" inputMode="numeric" value={f.committed_amount} onChange={(e) => setF({ ...f, committed_amount: e.target.value.replace(/\D/g, "") })} />
            </Field>
          </div>
          <Field label="Notes" htmlFor="pt-notes" optional><Textarea id="pt-notes" rows={3} value={f.notes} onChange={set("notes")} /></Field>
          <DialogFooter className="sm:justify-between">
            {p ? (
              confirmDelete ? (
                <span className="flex gap-2">
                  <Button type="button" variant="danger" loading={saving} onClick={() => run(() => api(`/admin/partners/${p.id}`, { method: "DELETE" }))}>Delete partner</Button>
                  <Button type="button" variant="ghost" onClick={() => setConfirmDelete(false)}>Keep</Button>
                </span>
              ) : (
                <Button type="button" variant="ghost" onClick={() => setConfirmDelete(true)}>Delete</Button>
              )
            ) : <span />}
            <Button type="submit" loading={saving}>{p ? "Save" : "Add partner"}</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
