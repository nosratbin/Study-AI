"use client";

import { useState, type FormEvent } from "react";
import { Alert, Button, Field, Input, LoadError, PageHeader, Spinner } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { AdminBillingNav } from "@/components/billing/admin-nav";
import { taka } from "@/components/billing/plan-cards";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import type { Product } from "@/lib/types";

const KIND: Record<Product["kind"], string> = {
  academy: "Academy",
  verified_certificate: "Verified certificate (per course)",
  project_evaluation: "Project evaluation (per project)",
};

export default function ProductsPage() {
  const list = useApi<Product[]>("/admin/products");
  return (
    <div className="space-y-6">
      <PageHeader
        title="Products"
        subtitle="One-off items: academies, verified certificates and project evaluations. They count in revenue and P&L, never in MRR. Prices need market validation, like the plan prices."
      />
      <AdminBillingNav />
      {list.error ? (
        <LoadError message={list.error.message} onRetry={list.reload} />
      ) : !list.data ? (
        <Spinner />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {list.data.map((p) => (
            <ProductCard key={p.id} product={p} onSaved={(n) => list.setData((d) => d && d.map((x) => (x.id === n.id ? n : x)))} />
          ))}
        </div>
      )}
    </div>
  );
}

function ProductCard({ product: p, onSaved }: { product: Product; onSaved: (p: Product) => void }) {
  const [price, setPrice] = useState(String(p.price));
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ tone: "error" | "success"; text: string } | null>(null);

  async function save(body: Partial<Product>) {
    setBusy(true);
    setMsg(null);
    try {
      const n = await api<Product>(`/admin/products/${p.id}`, { method: "PATCH", body });
      onSaved(n);
      setMsg({ tone: "success", text: "Saved." });
    } catch (e) {
      setMsg({ tone: "error", text: e instanceof ApiError ? e.message : "Could not save." });
    } finally {
      setBusy(false);
    }
  }

  function submit(e: FormEvent) {
    e.preventDefault();
    save({ price: Number(price) });
  }

  return (
    <Card className="animate-enter shadow-card">
      <CardHeader>
        <CardTitle as="h2" className="flex flex-wrap items-center gap-2">
          {p.name}
          <AnimatedBadge status={p.is_active ? "success" : "neutral"} size="sm">
            {p.is_active ? "On sale" : "Off"}
          </AnimatedBadge>
        </CardTitle>
        <CardDescription>
          {KIND[p.kind]}
          {p.included_in_plans.length > 0 && ` · included in ${p.included_in_plans.join(", ")}`}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        <p className="text-sm text-muted">{p.description}</p>
        <form onSubmit={submit} className="flex flex-wrap items-end gap-2">
          <Field label="Price (BDT, at least 10)" htmlFor={`price-${p.id}`}>
            <Input id={`price-${p.id}`} type="number" inputMode="numeric" min={10} step={1} required value={price} onChange={(e) => setPrice(e.target.value)} className="w-36" />
          </Field>
          <Button type="submit" loading={busy} disabled={Number(price) === p.price}>
            Save price
          </Button>
          <Button type="button" variant="secondary" disabled={busy} onClick={() => save({ is_active: !p.is_active })}>
            {p.is_active ? "Stop selling" : "Start selling"}
          </Button>
        </form>
        <p className="text-xs text-muted">Now {taka(p.price)}. Students who already bought it keep their access.</p>
        {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
      </CardContent>
    </Card>
  );
}
