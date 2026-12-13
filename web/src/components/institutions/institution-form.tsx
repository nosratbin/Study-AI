"use client";

import { useState } from "react";
import { Alert, Button, Field, Input, Select, Textarea } from "@/components/ui";
import { DialogFooter } from "@/components/vengeance/dialog";
import { INSTITUTION_KINDS, type InstitutionDetail, type InstitutionKind } from "@/lib/types";

/** Institution details (create and edit), used inside a dialog. */
export function InstitutionForm({ initial, onSubmit, saving, errors, error, submitLabel }: {
  initial?: Partial<InstitutionDetail>;
  onSubmit: (body: Record<string, unknown>) => void;
  saving: boolean;
  errors: Record<string, string>;
  error: string | null;
  submitLabel: string;
}) {
  const [f, setF] = useState({
    name: initial?.name ?? "", kind: (initial?.kind ?? "school") as InstitutionKind, district: initial?.district ?? "",
    website: initial?.website ?? "", contact_name: initial?.contact_name ?? "", contact_email: initial?.contact_email ?? "",
    contact_phone: initial?.contact_phone ?? "", notes: initial?.notes ?? "",
  });
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  const nul = (v: string) => v.trim() || null;
  return (
    <form
      className="space-y-4"
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit({ name: f.name, kind: f.kind, district: nul(f.district), website: nul(f.website), contact_name: nul(f.contact_name),
          contact_email: nul(f.contact_email), contact_phone: nul(f.contact_phone), notes: nul(f.notes) });
      }}
    >
      {error && <Alert>{error}</Alert>}
      <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_10rem]">
        <Field label="Name" htmlFor="i-name" error={errors.name}>
          <Input id="i-name" value={f.name} onChange={set("name")} invalid={!!errors.name} required />
        </Field>
        <Field label="Type" htmlFor="i-kind">
          <Select id="i-kind" value={f.kind} onChange={set("kind")}>
            {INSTITUTION_KINDS.map((k) => <option key={k.value} value={k.value}>{k.label}</option>)}
          </Select>
        </Field>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="District" htmlFor="i-district" optional><Input id="i-district" value={f.district} onChange={set("district")} /></Field>
        <Field label="Website" htmlFor="i-web" optional error={errors.website}>
          <Input id="i-web" value={f.website} onChange={set("website")} placeholder="https://" invalid={!!errors.website} />
        </Field>
      </div>
      <fieldset className="grid gap-3 sm:grid-cols-3">
        <legend className="mb-2 text-sm font-medium">Billing contact</legend>
        <Field label="Name" htmlFor="i-cname" optional><Input id="i-cname" value={f.contact_name} onChange={set("contact_name")} /></Field>
        <Field label="Email" htmlFor="i-cemail" optional error={errors.contact_email}>
          <Input id="i-cemail" type="email" value={f.contact_email} onChange={set("contact_email")} invalid={!!errors.contact_email} />
        </Field>
        <Field label="Phone" htmlFor="i-cphone" optional error={errors.contact_phone}>
          <Input id="i-cphone" value={f.contact_phone} onChange={set("contact_phone")} invalid={!!errors.contact_phone} />
        </Field>
      </fieldset>
      <Field label="Internal notes" htmlFor="i-notes" optional hint="Only IccheGhuri admins see these.">
        <Textarea id="i-notes" rows={3} value={f.notes} onChange={set("notes")} />
      </Field>
      <DialogFooter>
        <Button type="submit" loading={saving}>{submitLabel}</Button>
      </DialogFooter>
    </form>
  );
}
