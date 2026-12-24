"use client";

import { useState } from "react";
import clsx from "clsx";
import { Inbox, Mail, ShieldAlert } from "lucide-react";
import { Alert, Button, Card, EmptyState, LoadError, PageHeader, Spinner } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDeadline, type ContactMessage } from "@/lib/types";

const FILTERS = [
  { handled: false, label: "Waiting" },
  { handled: true, label: "Handled" },
];

export default function AdminMessagesPage() {
  const { user } = useAuth();
  if (user && user.role !== "admin")
    return (
      <EmptyState icon={<ShieldAlert className="size-7" />} title="Admins only">
        This page is for IccheGhuri administrators.
      </EmptyState>
    );
  return <Messages />;
}

function Messages() {
  const [handled, setHandled] = useState(false);
  return (
    <div className="space-y-6 animate-fade-up">
      <PageHeader title="Contact messages" subtitle="What people send through the public contact form. Reply by email, then mark the message as handled." />
      <div role="group" aria-label="Filter by status" className="flex gap-1 rounded-xl bg-surface p-1 sm:inline-flex">
        {FILTERS.map((f) => (
          <button
            key={f.label}
            type="button"
            aria-pressed={handled === f.handled}
            onClick={() => setHandled(f.handled)}
            className={clsx(
              "flex-1 rounded-lg px-4 py-2 text-sm font-medium",
              handled === f.handled ? "bg-card text-brand-700 shadow-sm" : "text-muted hover:text-ink",
            )}
          >
            {f.label}
          </button>
        ))}
      </div>
      {/* Keyed so switching the filter never shows the other list while the new one loads. */}
      <MessageList key={String(handled)} handled={handled} />
    </div>
  );
}

function MessageList({ handled }: { handled: boolean }) {
  const list = useApi<ContactMessage[]>(`/admin/contact-messages?handled=${handled}`);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState("");

  async function move(m: ContactMessage) {
    setBusy(m.id);
    setError(null);
    try {
      await api(`/admin/contact-messages/${m.id}`, { method: "PATCH", body: { handled: !handled } });
      list.setData((rows) => rows?.filter((x) => x.id !== m.id) ?? null);
      setNotice(`Message from ${m.name} ${handled ? "moved back to waiting" : "marked as handled"}.`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not update the message.");
    } finally {
      setBusy(null);
    }
  }

  if (list.error) return <LoadError message={list.error.message} onRetry={list.reload} />;
  if (!list.data) return <Spinner />;
  return (
    <div className="space-y-3">
      <p role="status" className="text-sm text-muted empty:hidden">
        {notice}
      </p>
      {error && <Alert>{error}</Alert>}
      {!list.data.length ? (
        <EmptyState icon={<Inbox className="size-7" />} title={handled ? "Nothing handled yet" : "No messages waiting"} />
      ) : (
        <ul className="space-y-3">
          {list.data.map((m) => (
            <li key={m.id}>
              <Card as="article" className="space-y-3 p-5">
                <header className="flex flex-col gap-1 sm:flex-row sm:items-start sm:justify-between sm:gap-4">
                  <div className="min-w-0">
                    <h2 className="font-semibold break-words">{m.subject || "No subject"}</h2>
                    <p className="text-sm break-words text-muted">
                      {m.name} · {m.email}
                    </p>
                  </div>
                  <time dateTime={m.created_at} className="shrink-0 text-xs text-muted">
                    {formatDeadline(m.created_at)}
                  </time>
                </header>
                <p className="rounded-xl bg-surface p-3 text-sm break-words whitespace-pre-wrap">{m.message}</p>
                <div className="flex flex-wrap items-center gap-3">
                  <Button size="sm" variant={handled ? "ghost" : "secondary"} loading={busy === m.id} disabled={!!busy} onClick={() => move(m)}>
                    {handled ? "Move back to waiting" : "Mark as handled"}
                    <span className="sr-only">: message from {m.name}</span>
                  </Button>
                  <a
                    className="inline-flex min-h-9 items-center gap-1.5 text-sm font-medium text-brand-600 hover:underline"
                    href={`mailto:${encodeURIComponent(m.email)}?subject=${encodeURIComponent(`Re: ${m.subject || "Your message to IccheGhuri"}`)}`}
                  >
                    <Mail className="size-4" aria-hidden /> Reply by email<span className="sr-only"> to {m.name}</span>
                  </a>
                </div>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
