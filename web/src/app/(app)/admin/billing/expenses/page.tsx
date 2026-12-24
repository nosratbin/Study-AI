"use client";

import { useState, type FormEvent } from "react";
import { Plus, Trash2 } from "lucide-react";
import { Alert, Button, Field, Input, LoadError, PageHeader, Select, Spinner } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { AdminBillingNav } from "@/components/billing/admin-nav";
import { dateFmt, taka } from "@/components/billing/plan-cards";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/vengeance/table";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { dhakaToday, EXPENSE_CATEGORIES, type Expense, type ExpenseCategory } from "@/lib/types";

const label = (c: ExpenseCategory) => EXPENSE_CATEGORIES.find((x) => x.value === c)?.label ?? c;

export default function ExpensesPage() {
  const [filter, setFilter] = useState<ExpenseCategory | "">("");
  const list = useApi<Expense[]>(`/admin/expenses?limit=200${filter ? `&category=${filter}` : ""}`);

  return (
    <div className="space-y-6">
      <PageHeader title="Expenses" subtitle="What it costs to run IccheGhuri: AI APIs, hosting, operations and marketing. Feeds the reports and gross profit." />
      <AdminBillingNav />
      <AddExpense onAdded={list.reload} />

      <Card className="animate-enter shadow-card [animation-delay:70ms]">
        <CardHeader>
          <CardTitle as="h2">All expenses</CardTitle>
          <CardDescription>
            {list.data ? `${list.data.length} shown · ${taka(list.data.reduce((s, e) => s + e.amount, 0))} total` : "Newest first."}
          </CardDescription>
          <CardAction>
            <Select aria-label="Filter by category" value={filter} onChange={(e) => setFilter(e.target.value as ExpenseCategory | "")} className="h-9 w-40">
              <option value="">All categories</option>
              {EXPENSE_CATEGORIES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
            </Select>
          </CardAction>
        </CardHeader>
        <CardContent>
          {list.error ? (
            <LoadError message={list.error.message} onRetry={list.reload} />
          ) : !list.data ? (
            <Spinner />
          ) : list.data.length === 0 ? (
            <p className="rounded-xl border border-dashed border-line p-5 text-center text-sm text-muted">No expenses recorded{filter ? " in this category" : " yet"}.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Date</TableHead>
                  <TableHead>Category</TableHead>
                  <TableHead>Description</TableHead>
                  <TableHead className="hidden md:table-cell">Vendor</TableHead>
                  <TableHead className="text-right">Amount</TableHead>
                  <TableHead><span className="sr-only">Delete</span></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {list.data.map((e) => (
                  <ExpenseRow key={e.id} expense={e} onDeleted={list.reload} />
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function ExpenseRow({ expense: e, onDeleted }: { expense: Expense; onDeleted: () => void }) {
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function remove() {
    setBusy(true);
    setError(null);
    try {
      await api(`/admin/expenses/${e.id}`, { method: "DELETE" });
      onDeleted();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete the expense.");
      setBusy(false);
      setConfirm(false);
    }
  }
  return (
    <TableRow>
      <TableCell className="whitespace-nowrap">{dateFmt.format(new Date(`${e.incurred_on}T12:00:00+06:00`))}</TableCell>
      <TableCell><AnimatedBadge size="sm" status={e.category === "ai_api" ? "info" : "neutral"} showIcon={false}>{label(e.category)}</AnimatedBadge></TableCell>
      <TableCell className="text-ink">{e.description}</TableCell>
      <TableCell className="hidden text-muted md:table-cell">{e.vendor ?? "—"}</TableCell>
      <TableCell className="text-right tabular-nums">{taka(e.amount)}</TableCell>
      <TableCell className="text-right whitespace-nowrap">
        {confirm ? (
          <>
            <Button size="sm" variant="danger" loading={busy} onClick={remove}>Delete</Button>
            <Button size="sm" variant="ghost" onClick={() => setConfirm(false)}>Keep</Button>
          </>
        ) : (
          <Button size="sm" variant="ghost" onClick={() => setConfirm(true)} aria-label={`Delete ${e.description}`}>
            <Trash2 className="size-4" aria-hidden />
          </Button>
        )}
        {error && <p role="alert" className="text-xs whitespace-normal text-danger">{error}</p>}
      </TableCell>
    </TableRow>
  );
}

function AddExpense({ onAdded }: { onAdded: () => void }) {
  const empty = { category: "ai_api" as ExpenseCategory, description: "", vendor: "", amount: "", incurred_on: dhakaToday() };
  const [form, setForm] = useState(empty);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  async function submit(ev: FormEvent) {
    ev.preventDefault();
    setSaving(true);
    setError(null);
    setErrors({});
    setSaved(false);
    try {
      await api("/admin/expenses", { method: "POST", body: { ...form, vendor: form.vendor || null, amount: Number(form.amount) } });
      setForm({ ...empty, category: form.category, incurred_on: form.incurred_on });
      setSaved(true);
      onAdded();
    } catch (e) {
      if (e instanceof ApiError) {
        setErrors(e.fieldErrors());
        setError(e.message);
      } else setError("Could not save the expense.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card className="animate-enter shadow-card">
      <CardHeader>
        <CardTitle as="h2">Add an expense</CardTitle>
        <CardDescription>Amounts in whole taka. Use the day the cost was incurred, not when it was paid.</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={submit} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-[160px_minmax(0,1fr)_180px_130px_160px_auto] lg:items-end">
          <Field label="Category" htmlFor="exp-cat">
            <Select id="exp-cat" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value as ExpenseCategory })}>
              {EXPENSE_CATEGORIES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
            </Select>
          </Field>
          <Field label="Description" htmlFor="exp-desc" error={errors.description}>
            <Input id="exp-desc" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="e.g. Gemini API, December" invalid={!!errors.description} />
          </Field>
          <Field label="Vendor" htmlFor="exp-vendor" optional>
            <Input id="exp-vendor" value={form.vendor} onChange={(e) => setForm({ ...form, vendor: e.target.value })} placeholder="e.g. Google" />
          </Field>
          <Field label="Amount ৳" htmlFor="exp-amount" error={errors.amount}>
            <Input id="exp-amount" inputMode="numeric" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value.replace(/\D/g, "") })} invalid={!!errors.amount} />
          </Field>
          <Field label="Date" htmlFor="exp-date" error={errors.incurred_on}>
            <Input id="exp-date" type="date" value={form.incurred_on} onChange={(e) => setForm({ ...form, incurred_on: e.target.value })} />
          </Field>
          <Button type="submit" loading={saving} disabled={!form.description.trim() || !form.amount}>
            <Plus className="size-4" aria-hidden /> Add
          </Button>
        </form>
        {error && <div className="mt-3"><Alert>{error}</Alert></div>}
        {saved && !error && <p className="mt-3 text-sm text-success">Expense added.</p>}
      </CardContent>
    </Card>
  );
}
