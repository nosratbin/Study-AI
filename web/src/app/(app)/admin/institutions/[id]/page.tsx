"use client";

import { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, ExternalLink, FileText, Pencil, Plus, ShieldCheck, ShieldOff, UserPlus } from "lucide-react";
import { Alert, Button, Field, Input, LoadError, Select, Spinner, Textarea } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { StatefulButton, type ButtonState } from "@/components/beui/button";
import { taka } from "@/components/billing/plan-cards";
import { InstitutionForm } from "@/components/institutions/institution-form";
import { day, kindLabel, LicenseBadge, methodLabel, PAYMENT_METHODS, SeatBar, StatusBadge } from "@/components/institutions/shared";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/vengeance/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/vengeance/table";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { dhakaToday, type InstitutionDetail, type InstitutionStatus, type License, type PlanAdmin } from "@/lib/types";

type DialogKind = { kind: "edit" } | { kind: "license" } | { kind: "pay"; license: License } | { kind: "renew"; license: License } | { kind: "change"; license: License };

export default function InstitutionAdminPage() {
  const { id } = useParams<{ id: string }>();
  const inst = useApi<InstitutionDetail>(`/admin/institutions/${id}`);
  const [dialog, setDialog] = useState<DialogKind | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [verifying, setVerifying] = useState<ButtonState>("idle");
  const [error, setError] = useState<string | null>(null);

  if (inst.error) return <LoadError message={inst.error.message} onRetry={inst.reload} />;
  if (!inst.data) return <Spinner label="Loading institution…" />;
  const d = inst.data;
  const done = (msg: string) => {
    setDialog(null);
    setNotice(msg);
    inst.reload();
  };

  async function setStatus(status: InstitutionStatus) {
    if (status === "suspended" && !window.confirm(`Suspend ${d.name}? Its ${d.students} students lose the licence plan until you reinstate it.`)) return;
    if (status === "verified") setVerifying("loading");
    let next: InstitutionDetail;
    try {
      next = await api<InstitutionDetail>(`/admin/institutions/${id}`, { method: "PATCH", body: { status } });
    } catch (e) {
      setVerifying("error");
      setNotice(null);
      setError(e instanceof ApiError ? e.message : "Could not change the status.");
      return;
    }
    setError(null);
    if (status === "verified") {
      setVerifying("success");
      await new Promise((r) => setTimeout(r, 700));
      setVerifying("idle");
    }
    inst.setData(next);
    setNotice(status === "verified" ? "Verified. Students can now join with the code." : status === "suspended" ? "Suspended. Its students lose the licence plan until you reinstate it." : null);
  }

  return (
    <div className="space-y-6">
      <Link href="/admin/institutions" className="inline-flex items-center gap-1.5 text-sm font-medium text-muted hover:text-ink">
        <ArrowLeft className="size-4" aria-hidden /> All institutions
      </Link>

      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-[1.75rem] font-semibold tracking-[-0.022em] sm:text-[2.06rem]">{d.name}</h1>
            <StatusBadge status={d.status} />
          </div>
          <p className="mt-1 text-muted">{kindLabel(d.kind)}{d.district ? ` · ${d.district}` : ""} · {d.students} students · {d.staff} staff</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" size="sm" onClick={() => setDialog({ kind: "edit" })}><Pencil className="size-4" aria-hidden /> Edit</Button>
          {d.status !== "verified" ? (
            <StatefulButton size="sm" state={verifying} icon={<ShieldCheck className="size-4" aria-hidden />} loadingText="Verifying" successText="Verified" onClick={() => setStatus("verified")}>
              {d.status === "suspended" ? "Reinstate" : "Verify"}
            </StatefulButton>
          ) : (
            <Button variant="ghost" size="sm" onClick={() => setStatus("suspended")}><ShieldOff className="size-4" aria-hidden /> Suspend</Button>
          )}
          {d.status === "verified" && (
            <Link href={`/institution?id=${d.id}`} className="inline-flex h-9 items-center gap-1.5 rounded-xl border border-line px-3 text-sm font-medium hover:bg-muted-bg">
              Open portal <ExternalLink className="size-3.5" aria-hidden />
            </Link>
          )}
        </div>
      </header>
      {notice && <Alert tone="success">{notice}</Alert>}
      {error && <Alert>{error}</Alert>}

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <Card className="animate-enter shadow-card">
          <CardHeader>
            <CardTitle as="h2">Licences</CardTitle>
            <CardDescription>Seats on a plan for a fixed term. Record the payment when the money arrives; that issues the invoice.</CardDescription>
            <CardAction>
              <Button size="sm" variant="secondary" onClick={() => setDialog({ kind: "license" })}><Plus className="size-4" aria-hidden /> New licence</Button>
            </CardAction>
          </CardHeader>
          <CardContent>
            {d.licenses.length === 0 ? (
              <p className="rounded-xl border border-dashed border-line p-5 text-center text-sm text-muted">No licences yet.</p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Term</TableHead>
                    <TableHead className="hidden sm:table-cell">Seats</TableHead>
                    <TableHead className="text-right">Amount</TableHead>
                    <TableHead><span className="sr-only">Actions</span></TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {d.licenses.map((l) => (
                    <LicenseRow key={l.id} license={l} canRenew={!d.licenses.some((x) => x.renewed_from_id === l.id && x.state !== "canceled")}
                      onPay={() => setDialog({ kind: "pay", license: l })} onRenew={() => setDialog({ kind: "renew", license: l })}
                      onChange={() => setDialog({ kind: "change", license: l })} onCanceled={() => done("Licence canceled.")} />
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>

        <div className="space-y-6">
          <Card className="animate-enter shadow-card [animation-delay:70ms]">
            <CardHeader>
              <CardTitle as="h2">Details</CardTitle>
            </CardHeader>
            <CardContent>
              <dl className="space-y-3 text-sm">
                <Row label="Join code">{d.join_code ? <span className="font-mono font-semibold tracking-wider text-ink">{d.join_code}</span> : "Issued when verified"}</Row>
                <Row label="Billing contact">
                  {d.contact_name || d.contact_email || d.contact_phone ? (
                    <>{d.contact_name}{d.contact_email && <span className="block">{d.contact_email}</span>}{d.contact_phone && <span className="block">{d.contact_phone}</span>}</>
                  ) : "—"}
                </Row>
                {d.website && <Row label="Website"><a href={d.website} target="_blank" rel="noreferrer" className="text-brand-600 hover:underline">{d.website.replace(/^https?:\/\//, "")}</a></Row>}
                <Row label="Pending invites">{d.pending_invites}</Row>
                {d.verified_at && <Row label="Verified">{day(d.verified_at.slice(0, 10))}</Row>}
                {d.notes && <Row label="Notes"><span className="whitespace-pre-line">{d.notes}</span></Row>}
              </dl>
            </CardContent>
          </Card>

          <StaffCard inst={d} onChange={(next) => inst.setData(next)} />
        </div>
      </div>

      {dialog?.kind === "edit" && <EditDialog inst={d} onClose={() => setDialog(null)} onSaved={(next) => { setDialog(null); inst.setData(next); }} />}
      {dialog?.kind === "license" && <LicenseDialog instId={d.id} onClose={() => setDialog(null)} onSaved={() => done("Licence added. Record the payment once it arrives.")} />}
      {dialog?.kind === "pay" && <PaymentDialog license={dialog.license} onClose={() => setDialog(null)} onSaved={() => done("Payment recorded and invoice issued. The institution's admins were notified.")} />}
      {dialog?.kind === "renew" && <RenewDialog license={dialog.license} onClose={() => setDialog(null)} onSaved={() => done("Renewal scheduled. It starts the day after the current term ends.")} />}
      {dialog?.kind === "change" && <ChangeDialog license={dialog.license} onClose={() => setDialog(null)} onSaved={() => done("Licence updated.")} />}
    </div>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="grid grid-cols-[7.5rem_minmax(0,1fr)] gap-3">
      <dt className="text-muted">{label}</dt>
      <dd className="min-w-0 break-words">{children}</dd>
    </div>
  );
}

function LicenseRow({ license: l, canRenew, onPay, onRenew, onChange, onCanceled }: {
  license: License; canRenew: boolean; onPay: () => void; onRenew: () => void; onChange: () => void; onCanceled: () => void;
}) {
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function cancel() {
    setBusy(true);
    setError(null);
    try {
      await api(`/admin/licenses/${l.id}/cancel`, { method: "POST" });
      onCanceled();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not cancel the licence.");
    } finally {
      setBusy(false);
      setConfirm(false);
    }
  }
  const live = l.state === "active" || l.state === "scheduled";
  return (
    <TableRow>
      <TableCell>
        <div className="flex flex-wrap items-center gap-2"><span className="font-medium text-ink">{l.plan_name}</span><LicenseBadge license={l} /></div>
        <span className="block text-xs text-muted">{day(l.starts_on)} – {day(l.ends_on)}{l.contract_ref ? ` · ${l.contract_ref}` : ""}</span>
      </TableCell>
      <TableCell className="hidden sm:table-cell"><SeatBar used={l.state === "active" ? l.seats_used : 0} seats={l.seats} /></TableCell>
      <TableCell className="text-right">
        <span className="tabular-nums">{taka(l.amount)}</span>
        {l.paid_at ? (
          <span className="block text-xs text-success">Paid · {methodLabel(l.payment_method)}</span>
        ) : (
          <span className="block text-xs text-muted">Awaiting payment</span>
        )}
      </TableCell>
      <TableCell className="text-right whitespace-nowrap">
        {confirm ? (
          <>
            <Button size="sm" variant="danger" loading={busy} onClick={cancel}>Cancel licence</Button>
            <Button size="sm" variant="ghost" onClick={() => setConfirm(false)}>Keep</Button>
          </>
        ) : (
          <div className="flex justify-end gap-1">
            {l.invoice_number && (
              <Link href={`/institution/invoices/${l.id}`} className="inline-flex h-8 items-center gap-1 rounded-lg px-2 text-sm text-muted hover:bg-muted-bg hover:text-ink" title={l.invoice_number}>
                <FileText className="size-4" aria-hidden /> Invoice
              </Link>
            )}
            {!l.paid_at && l.state !== "canceled" && <Button size="sm" variant="secondary" onClick={onPay}>Record payment</Button>}
            {live && canRenew && <Button size="sm" variant="ghost" onClick={onRenew}>Renew</Button>}
            {live && <Button size="sm" variant="ghost" onClick={onChange}>Change</Button>}
            {live && <Button size="sm" variant="ghost" onClick={() => setConfirm(true)}>Cancel</Button>}
          </div>
        )}
        {error && <p role="alert" className="text-xs whitespace-normal text-danger">{error}</p>}
      </TableCell>
    </TableRow>
  );
}

function StaffCard({ inst, onChange }: { inst: InstitutionDetail; onChange: (d: InstitutionDetail) => void }) {
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<"admin" | "teacher">("admin");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  async function add(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      onChange(await api<InstitutionDetail>(`/admin/institutions/${inst.id}/staff`, { method: "POST", body: { email, role } }));
      setEmail("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add.");
    } finally {
      setSaving(false);
    }
  }
  return (
    <Card className="animate-enter shadow-card [animation-delay:140ms]">
      <CardHeader>
        <CardTitle as="h2">Staff</CardTitle>
        <CardDescription>Institution admins invite students and teachers, and see licences and invoices.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {inst.staff_members.length ? (
          <ul className="divide-y divide-line">
            {inst.staff_members.map((m) => (
              <li key={m.user_id} className="flex items-center justify-between gap-3 py-2 text-sm">
                <span className="min-w-0">
                  <span className="block truncate font-medium text-ink">{m.full_name}</span>
                  <span className="block truncate text-xs text-muted">{m.email}</span>
                </span>
                <AnimatedBadge size="sm" status={m.role === "admin" ? "info" : "neutral"} pulse={false}>{m.role === "admin" ? "Admin" : "Teacher"}</AnimatedBadge>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-muted">No staff yet. Add the institution&apos;s first admin.</p>
        )}
        <form onSubmit={add} className="space-y-2">
          {error && <Alert>{error}</Alert>}
          <Field label="Add by email" htmlFor="s-email" hint="Must be a teacher account. The institution's admin can invite anyone else from its portal.">
            <Input id="s-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </Field>
          <div className="flex gap-2">
            <Select aria-label="Role" value={role} onChange={(e) => setRole(e.target.value as "admin" | "teacher")} className="flex-1">
              <option value="admin">Institution admin</option>
              <option value="teacher">Teacher</option>
            </Select>
            <Button type="submit" variant="secondary" loading={saving}><UserPlus className="size-4" aria-hidden /> Add</Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

function useSubmit<T>(onSaved: (r: T) => void) {
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  async function submit(path: string, method: "POST" | "PATCH", body: unknown) {
    setSaving(true);
    setError(null);
    setErrors({});
    try {
      onSaved(await api<T>(path, { method, body }));
    } catch (e) {
      if (e instanceof ApiError) {
        setErrors(e.fieldErrors());
        setError(e.message);
      } else setError("Could not save.");
    } finally {
      setSaving(false);
    }
  }
  return { submit, errors, error, saving };
}

function EditDialog({ inst, onClose, onSaved }: { inst: InstitutionDetail; onClose: () => void; onSaved: (d: InstitutionDetail) => void }) {
  const { submit, errors, error, saving } = useSubmit<InstitutionDetail>(onSaved);
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>Edit {inst.name}</DialogTitle>
          <DialogDescription>Verification and suspension are on the page itself.</DialogDescription>
        </DialogHeader>
        <InstitutionForm initial={inst} onSubmit={(b) => submit(`/admin/institutions/${inst.id}`, "PATCH", b)} saving={saving} errors={errors} error={error} submitLabel="Save" />
      </DialogContent>
    </Dialog>
  );
}

function LicenseDialog({ instId, onClose, onSaved }: { instId: string; onClose: () => void; onSaved: () => void }) {
  const plans = useApi<PlanAdmin[]>("/admin/plans");
  const start = dhakaToday();
  const end = new Date(`${start}T00:00:00Z`);
  end.setUTCFullYear(end.getUTCFullYear() + 1);
  end.setUTCDate(end.getUTCDate() - 1);
  const [f, setF] = useState({ plan_slug: "institution", seats: "50", amount: "", starts_on: start, ends_on: end.toISOString().slice(0, 10), contract_ref: "", note: "" });
  const { submit, errors, error, saving } = useSubmit(onSaved);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  const options = (plans.data ?? []).filter((p) => p.slug !== "free" && p.is_active);
  const perSeat = Number(f.amount) && Number(f.seats) ? Math.round(Number(f.amount) / Number(f.seats)) : null;
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>New licence</DialogTitle>
          <DialogDescription>Students who join get this plan from the start date to the end date (both included).</DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={(e) => {
          e.preventDefault();
          submit(`/admin/institutions/${instId}/licenses`, "POST", { ...f, seats: Number(f.seats), amount: Number(f.amount || 0),
            contract_ref: f.contract_ref.trim() || null, note: f.note.trim() || null });
        }}>
          {error && <Alert>{error}</Alert>}
          <Field label="Plan students get" htmlFor="l-plan" error={errors.plan_slug}>
            <Select id="l-plan" value={f.plan_slug} onChange={set("plan_slug")}>
              {options.map((p) => <option key={p.slug} value={p.slug}>{p.name}</option>)}
            </Select>
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Seats" htmlFor="l-seats" error={errors.seats}>
              <Input id="l-seats" inputMode="numeric" value={f.seats} onChange={(e) => setF({ ...f, seats: e.target.value.replace(/\D/g, "") })} invalid={!!errors.seats} />
            </Field>
            <Field label="Contract total (৳)" htmlFor="l-amount" error={errors.amount} hint={perSeat ? `${taka(perSeat)} a seat` : undefined}>
              <Input id="l-amount" inputMode="numeric" value={f.amount} onChange={(e) => setF({ ...f, amount: e.target.value.replace(/\D/g, "") })} invalid={!!errors.amount} />
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Starts" htmlFor="l-start" error={errors.starts_on}><Input id="l-start" type="date" value={f.starts_on} onChange={set("starts_on")} /></Field>
            <Field label="Ends" htmlFor="l-end" error={errors.ends_on}><Input id="l-end" type="date" value={f.ends_on} onChange={set("ends_on")} /></Field>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Contract reference" htmlFor="l-ref" optional><Input id="l-ref" value={f.contract_ref} onChange={set("contract_ref")} placeholder="e.g. DMS-2027-01" /></Field>
            <Field label="Note" htmlFor="l-note" optional><Input id="l-note" value={f.note} onChange={set("note")} /></Field>
          </div>
          <DialogFooter><Button type="submit" loading={saving}>Add licence</Button></DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function PaymentDialog({ license: l, onClose, onSaved }: { license: License; onClose: () => void; onSaved: () => void }) {
  const [f, setF] = useState({ method: "test", reference: "", paid_on: dhakaToday() });
  const { submit, error, saving } = useSubmit(onSaved);
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Record payment of {taka(l.amount)}</DialogTitle>
          <DialogDescription>{l.institution_name} · {l.seats} seats of {l.plan_name}. This issues the invoice and counts as revenue on the payment day.</DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); submit(`/admin/licenses/${l.id}/payment`, "POST", { ...f, reference: f.reference.trim() || null }); }}>
          {error && <Alert>{error}</Alert>}
          <Field label="Method" htmlFor="p-method">
            <Select id="p-method" value={f.method} onChange={(e) => setF({ ...f, method: e.target.value })}>
              {PAYMENT_METHODS.map((m) => <option key={m.value} value={m.value}>{m.label}</option>)}
            </Select>
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Reference" htmlFor="p-ref" optional><Input id="p-ref" value={f.reference} onChange={(e) => setF({ ...f, reference: e.target.value })} placeholder="Bank or cheque no." /></Field>
            <Field label="Paid on" htmlFor="p-day"><Input id="p-day" type="date" value={f.paid_on} max={dhakaToday()} onChange={(e) => setF({ ...f, paid_on: e.target.value })} /></Field>
          </div>
          <DialogFooter><Button type="submit" loading={saving}>Record payment</Button></DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function RenewDialog({ license: l, onClose, onSaved }: { license: License; onClose: () => void; onSaved: () => void }) {
  const [f, setF] = useState({ months: "12", seats: String(l.seats), amount: String(l.amount) });
  const { submit, error, errors, saving } = useSubmit(onSaved);
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Renew licence</DialogTitle>
          <DialogDescription>The new term starts on the day after {day(l.ends_on)}, so students keep their plan without a gap.</DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); submit(`/admin/licenses/${l.id}/renew`, "POST", { months: Number(f.months), seats: Number(f.seats), amount: Number(f.amount || 0) }); }}>
          {error && <Alert>{error}</Alert>}
          <div className="grid grid-cols-3 gap-3">
            <Field label="Months" htmlFor="r-months" error={errors.months}><Input id="r-months" inputMode="numeric" value={f.months} onChange={(e) => setF({ ...f, months: e.target.value.replace(/\D/g, "") })} /></Field>
            <Field label="Seats" htmlFor="r-seats" error={errors.seats}><Input id="r-seats" inputMode="numeric" value={f.seats} onChange={(e) => setF({ ...f, seats: e.target.value.replace(/\D/g, "") })} /></Field>
            <Field label="Total (৳)" htmlFor="r-amount" error={errors.amount}><Input id="r-amount" inputMode="numeric" value={f.amount} onChange={(e) => setF({ ...f, amount: e.target.value.replace(/\D/g, "") })} /></Field>
          </div>
          <DialogFooter><Button type="submit" loading={saving}>Schedule renewal</Button></DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function ChangeDialog({ license: l, onClose, onSaved }: { license: License; onClose: () => void; onSaved: () => void }) {
  const [f, setF] = useState({ seats: String(l.seats), ends_on: l.ends_on, note: l.note ?? "" });
  const { submit, error, errors, saving } = useSubmit(onSaved);
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Change licence</DialogTitle>
          <DialogDescription>Add seats or extend the term. {l.paid_at ? "The amount is fixed once paid." : ""} Fewer seats than students in use only stops new joins.</DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); submit(`/admin/licenses/${l.id}`, "PATCH", { seats: Number(f.seats), ends_on: f.ends_on, note: f.note.trim() || null }); }}>
          {error && <Alert>{error}</Alert>}
          <div className="grid grid-cols-2 gap-3">
            <Field label="Seats" htmlFor="c-seats" error={errors.seats} hint={`${l.seats_used} in use`}><Input id="c-seats" inputMode="numeric" value={f.seats} onChange={(e) => setF({ ...f, seats: e.target.value.replace(/\D/g, "") })} /></Field>
            <Field label="Ends" htmlFor="c-end" error={errors.ends_on}><Input id="c-end" type="date" value={f.ends_on} min={l.starts_on} onChange={(e) => setF({ ...f, ends_on: e.target.value })} /></Field>
          </div>
          <Field label="Note" htmlFor="c-note" optional><Textarea id="c-note" rows={2} value={f.note} onChange={(e) => setF({ ...f, note: e.target.value })} /></Field>
          <DialogFooter><Button type="submit" loading={saving}>Save</Button></DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
