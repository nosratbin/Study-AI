"use client";

import { useState } from "react";
import clsx from "clsx";
import { ExternalLink, ShieldAlert, UserCheck } from "lucide-react";
import { Alert, Badge, Button, Card, EmptyState, Field, LoadError, PageHeader, Spinner, Textarea } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { useUnsaved } from "@/lib/use-unsaved";
import { formatDay, timeAgo, type AdminTeacherApplication, type TeacherApplicationStatus, type TeacherCheck } from "@/lib/types";

const PAGE = 10;
const FILTERS: { value: TeacherApplicationStatus; label: string }[] = [
  { value: "pending", label: "Waiting" },
  { value: "approved", label: "Approved" },
  { value: "rejected", label: "Sent back" },
];
const CHECKS: Record<TeacherCheck, string> = {
  work_email: "Work email confirmed by code",
  staff_page: "Named on the institution's own website",
  phone_call: "Confirmed by phone with the institution",
  vouched: "A verified institution vouches for them",
};

export default function AdminTeachersPage() {
  const { user } = useAuth();
  if (user && user.role !== "admin")
    return (
      <EmptyState icon={<ShieldAlert className="size-7" />} title="Admins only">
        This page is for IccheGhuri administrators.
      </EmptyState>
    );
  return <Applications />;
}

function Applications() {
  const [filter, setFilter] = useState<TeacherApplicationStatus>("pending");
  const [offset, setOffset] = useState(0);
  const list = useApi<{ items: AdminTeacherApplication[]; total: number }>(`/admin/teacher-applications?status=${filter}&limit=${PAGE}&offset=${offset}`);
  const show = (status: TeacherApplicationStatus, from = 0) => {
    list.setData(null); // the old list doesn't belong under the new filter
    setFilter(status);
    setOffset(from);
  };

  return (
    <div className="space-y-6 animate-fade-up">
      <PageHeader title="Teacher applications" subtitle="Approve someone only after you have confirmed the job itself. What you checked is recorded." />
      <div role="group" aria-label="Filter by status" className="flex gap-1 overflow-x-auto rounded-xl bg-surface p-1 sm:inline-flex">
        {FILTERS.map((f) => (
          <button
            key={f.value}
            aria-pressed={filter === f.value}
            onClick={() => filter !== f.value && show(f.value)}
            className={clsx(
              "whitespace-nowrap rounded-lg px-4 py-2 text-sm font-medium",
              filter === f.value ? "bg-card text-brand-700 shadow-sm" : "text-muted hover:text-ink",
            )}
          >
            {f.label}
          </button>
        ))}
      </div>
      {filter === "pending" && (
        <details className="rounded-xl border border-line bg-card px-4 py-3 text-sm">
          <summary className="cursor-pointer font-medium">How to check</summary>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-muted">
            <li>A work email shows they belong to the institution, not that they teach. Many students have one too.</li>
            <li>A staff page counts only on the institution&apos;s own website. A copy of a school site is quick to build, so find the site yourself.</li>
            <li>Call the number from an official listing (search the EIIN), never one the applicant gives you.</li>
          </ul>
        </details>
      )}
      {list.error ? (
        <LoadError message={list.error.message} onRetry={list.reload} />
      ) : !list.data ? (
        <Spinner />
      ) : !list.data.items.length ? (
        offset > 0 ? (
          <Button variant="secondary" size="sm" onClick={() => show(filter)}>Back to the first page</Button>
        ) : (
          <EmptyState icon={<UserCheck className="size-7" />} title="Nothing here">
            {filter === "pending" ? "No applications are waiting." : "No applications with this status."}
          </EmptyState>
        )
      ) : (
        <>
          <ul className="space-y-3">
            {list.data.items.map((a) => (
              <Row key={a.id} a={a} onDone={list.reload} />
            ))}
          </ul>
          {list.data.total > PAGE && (
            <div className="flex items-center justify-between gap-3 text-sm text-muted">
              <Button variant="secondary" size="sm" disabled={!offset} onClick={() => show(filter, offset - PAGE)}>Previous</Button>
              <span className="tabular-nums">{offset + 1}–{offset + list.data.items.length} of {list.data.total}</span>
              <Button variant="secondary" size="sm" disabled={offset + PAGE >= list.data.total} onClick={() => show(filter, offset + PAGE)}>Next</Button>
            </div>
          )}
        </>
      )}
    </div>
  );
}

function Row({ a, onDone }: { a: AdminTeacherApplication; onDone: () => void }) {
  const [mode, setMode] = useState<"approve" | "reject" | null>(null);
  return (
    <li>
      <Card className="space-y-4 p-5">
        <div>
          <div className="flex flex-wrap items-center gap-1.5">
            <h2 className="mr-1 font-semibold">{a.full_name}</h2>
            {a.vouched_by && <Badge tone="success">Vouched by {a.vouched_by}</Badge>}
            {a.work_email_verified && <Badge tone="success">Work email confirmed</Badge>}
            {a.earlier > 0 && <Badge>{a.earlier === 1 ? "Applied once before" : `Applied ${a.earlier} times before`}</Badge>}
          </div>
          <p className="mt-0.5 break-words text-sm text-muted">
            {a.email} · joined {formatDay(a.account_created_at)} · applied {timeAgo(a.created_at)}
          </p>
        </div>
        <dl className="grid gap-x-4 gap-y-1 text-sm sm:grid-cols-[8rem_minmax(0,1fr)]">
          <Fact label="Institution">{a.institution}</Fact>
          <Fact label="Position">{a.position}</Fact>
          <Fact label="Subjects">{a.subjects.join(", ")}</Fact>
          <Fact label="Work email">{a.work_email ? `${a.work_email}${a.work_email_verified ? "" : " (not confirmed)"}` : "Not given"}</Fact>
          <Fact label="Staff page">
            {a.proof_url ? (
              <a href={a.proof_url} target="_blank" rel="noopener noreferrer" className="inline-flex max-w-full items-center gap-1 text-brand-600 hover:underline">
                <span className="min-w-0 break-all">{a.proof_url}</span> <ExternalLink className="size-3.5 shrink-0" aria-hidden />
              </a>
            ) : "Not given"}
          </Fact>
          <Fact label="EIIN">{a.eiin ?? "Not given"}</Fact>
          {a.note && <Fact label="Their note"><span className="whitespace-pre-wrap">{a.note}</span></Fact>}
        </dl>
        {a.work_email_taken && <Alert>Another account already uses this work email. Find out which one is real before you approve.</Alert>}
        {a.status !== "pending" ? (
          <div className="rounded-xl bg-surface p-4 text-sm">
            <p className="font-medium">
              {a.status === "approved" ? "Approved" : "Sent back"}
              {a.decided_by_name ? ` by ${a.decided_by_name}` : ""}
              {a.decided_at ? ` on ${formatDay(a.decided_at)}` : ""}
            </p>
            {a.checks.length > 0 && <p className="mt-1 text-muted">{a.checks.map((c) => CHECKS[c]).join(" · ")}</p>}
            {a.decision_note && <p className="mt-1 whitespace-pre-wrap">{a.decision_note}</p>}
          </div>
        ) : mode ? (
          <Decide key={mode} a={a} mode={mode} onCancel={() => setMode(null)} onDone={onDone} />
        ) : (
          <div className="flex gap-2">
            <Button size="sm" onClick={() => setMode("approve")}>Approve</Button>
            <Button size="sm" variant="secondary" onClick={() => setMode("reject")}>Send back</Button>
          </div>
        )}
      </Card>
    </li>
  );
}

function Fact({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="contents">
      <dt className="text-muted">{label}</dt>
      <dd className="mb-1 min-w-0 break-words sm:mb-0">{children}</dd>
    </div>
  );
}

/** Two separate forms, so a private note about a check can't be sent to the applicant as a reason by mistake. */
function Decide({ a, mode, onCancel, onDone }: { a: AdminTeacherApplication; mode: "approve" | "reject"; onCancel: () => void; onDone: () => void }) {
  const [checks, setChecks] = useState<TeacherCheck[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { touch, clear, leave } = useUnsaved("Discard what you wrote?");
  const approving = mode === "approve";
  const options: TeacherCheck[] = a.vouched_by ? ["staff_page", "phone_call", "vouched"] : ["staff_page", "phone_call"];

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (approving && !checks.length) return setError("Tick what you checked. A work email alone isn't enough.");
    if (text.trim().length < 5) return setError(approving ? "Write what you found, for example where the name is listed." : "Tell the applicant what to change.");
    setBusy(true);
    setError(null);
    try {
      await api(`/admin/teacher-applications/${a.id}/${mode}`, {
        method: "POST",
        body: approving ? { checks, note: text.trim() } : { reason: text.trim() },
      });
      clear();
      onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save.");
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} noValidate className="space-y-4 rounded-xl border border-line p-4">
      {error && <Alert>{error}</Alert>}
      {approving && (
        <fieldset>
          <legend className="text-sm font-medium">What did you check?</legend>
          <div className="mt-2 space-y-2">
            {options.map((c) => (
              <label key={c} className="flex items-start gap-3 text-sm">
                <input
                  type="checkbox"
                  className="mt-0.5 size-4 accent-brand-500"
                  checked={checks.includes(c)}
                  onChange={(e) => {
                    touch();
                    setChecks(e.target.checked ? [...checks, c] : checks.filter((x) => x !== c));
                  }}
                />
                {CHECKS[c]}
              </label>
            ))}
          </div>
        </fieldset>
      )}
      <Field
        label={approving ? "What you found" : "What should they change?"}
        htmlFor={`d-${a.id}`}
        hint={approving ? "Only admins see this." : "The applicant gets this by email and can apply again."}
      >
        <Textarea
          id={`d-${a.id}`}
          rows={3}
          maxLength={1000}
          value={text}
          onChange={(e) => {
            touch();
            setText(e.target.value);
          }}
        />
      </Field>
      {approving && (
        <p className="text-sm text-muted">They can then see students&apos; learning progress, write courses and review projects.</p>
      )}
      <div className="flex gap-2">
        <Button type="submit" size="sm" loading={busy}>{approving ? "Approve teacher" : "Send back"}</Button>
        <Button type="button" size="sm" variant="ghost" disabled={busy} onClick={() => leave() && onCancel()}>Cancel</Button>
      </div>
    </form>
  );
}
