"use client";

import { useId, useState, type FormEvent } from "react";
import { ChevronDown, Pencil } from "lucide-react";
import { CodeText } from "@/components/learning/code-text";
import { Alert, Button, Field, Input, LoadError, PageHeader, Spinner, Textarea } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { AdminBillingNav } from "@/components/billing/admin-nav";
import { api, ApiError } from "@/lib/api";
import { topicLabel } from "@/lib/topics";
import { useApi } from "@/lib/use-api";
import type { AdminExam, AdminQuestion } from "@/lib/types";

/**
 * Exam review. Drafted exams stay unpublished until an admin has checked every question and answer key here:
 * a paid exam with a wrong key does more harm than no exam. Answer keys appear on this page only.
 */
export default function ExamReviewPage() {
  const list = useApi<AdminExam[]>("/admin/exams");
  const replace = (n: AdminExam) => list.setData((d) => d && d.map((x) => (x.id === n.id ? n : x)));
  return (
    <div className="space-y-6">
      <PageHeader
        title="Exam review"
        subtitle="Final exams for academies and verified certificates, and advanced practice tests. Check each answer key, fix anything wrong, then publish."
      />
      <AdminBillingNav />
      {list.error ? (
        <LoadError message={list.error.message} onRetry={list.reload} />
      ) : !list.data ? (
        <Spinner />
      ) : list.data.length === 0 ? (
        <p className="rounded-xl border border-dashed border-line p-5 text-center text-sm text-muted">No exams yet. Run the seed to create the drafts.</p>
      ) : (
        list.data.map((e) => <ExamCard key={e.id} exam={e} onChange={replace} />)
      )}
    </div>
  );
}

function ExamCard({ exam: e, onChange }: { exam: AdminExam; onChange: (e: AdminExam) => void }) {
  const [open, setOpen] = useState(false);
  const [pass, setPass] = useState(String(e.pass_percent ?? 70));
  const [attempts, setAttempts] = useState(String(e.max_attempts ?? 3));
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ tone: "error" | "success"; text: string } | null>(null);
  const exam = e.kind === "final_exam";

  async function save(body: Record<string, unknown>, done: string) {
    setBusy(true);
    setMsg(null);
    try {
      onChange(await api<AdminExam>(`/admin/exams/${e.id}`, { method: "PATCH", body }));
      setMsg({ tone: "success", text: done });
    } catch (err) {
      setMsg({ tone: "error", text: err instanceof ApiError ? err.message : "Could not save." });
    } finally {
      setBusy(false);
    }
  }

  function saveSettings(ev: FormEvent) {
    ev.preventDefault();
    save({ pass_percent: Number(pass), max_attempts: Number(attempts) }, "Settings saved.");
  }

  return (
    <Card className="animate-enter shadow-card">
      <CardHeader>
        <CardTitle as="h2" className="flex flex-wrap items-center gap-2">
          {e.title}
          <AnimatedBadge status={e.is_published ? "success" : "warning"} size="sm">
            {e.is_published ? "Published" : "Draft · not reviewed"}
          </AnimatedBadge>
        </CardTitle>
        <CardDescription>
          {exam ? (e.academy_name ? `${e.academy_name} Academy exam` : `Verified certificate · ${e.course_title}`) : `Advanced practice test · ${topicLabel(e.topic)}`}
          {` · ${e.questions.length} questions`}
          {e.time_limit_min && ` · ${e.time_limit_min} min`}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <form onSubmit={saveSettings} className="flex flex-wrap items-end gap-2">
          {exam && (
            <>
              <Field label="Pass mark (%)" htmlFor={`pass-${e.id}`}>
                <Input id={`pass-${e.id}`} type="number" inputMode="numeric" min={40} max={100} required value={pass} onChange={(x) => setPass(x.target.value)} className="w-28" />
              </Field>
              <Field label="Attempts" htmlFor={`att-${e.id}`}>
                <Input id={`att-${e.id}`} type="number" inputMode="numeric" min={1} max={10} required value={attempts} onChange={(x) => setAttempts(x.target.value)} className="w-24" />
              </Field>
              <Button type="submit" variant="secondary" loading={busy}>
                Save
              </Button>
            </>
          )}
          <Button
            type="button"
            variant={e.is_published ? "secondary" : "primary"}
            disabled={busy}
            onClick={() => save({ is_published: !e.is_published }, e.is_published ? "Unpublished." : "Published. Students can take it now.")}
          >
            {e.is_published ? "Unpublish" : "Publish after review"}
          </Button>
        </form>
        {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}

        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          aria-expanded={open}
          className="flex w-full items-center justify-between rounded-xl border border-line px-4 py-3 text-left text-sm font-medium hover:bg-surface"
        >
          {open ? "Hide" : "Check"} questions and answer keys
          <ChevronDown className={`size-4 text-muted transition-transform ${open ? "rotate-180" : ""}`} aria-hidden />
        </button>
        {open && (
          <ol className="space-y-3">
            {e.questions.map((q, i) => (
              <QuestionRow key={q.id} n={i + 1} q={q} onChange={onChange} />
            ))}
          </ol>
        )}
      </CardContent>
    </Card>
  );
}

function QuestionRow({ n, q, onChange }: { n: number; q: AdminQuestion; onChange: (e: AdminExam) => void }) {
  const [editing, setEditing] = useState(false);
  const [prompt, setPrompt] = useState(q.prompt);
  const [options, setOptions] = useState(q.options);
  const [key, setKey] = useState(q.correct_option);
  const [explanation, setExplanation] = useState(q.explanation ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const group = useId();

  function edit() {
    setPrompt(q.prompt); // start from the saved question, not from edits that were cancelled
    setOptions(q.options);
    setKey(q.correct_option);
    setExplanation(q.explanation ?? "");
    setError(null);
    setEditing(true);
  }

  async function submit(ev: FormEvent) {
    ev.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onChange(await api<AdminExam>(`/admin/exam-questions/${q.id}`, { method: "PATCH", body: { prompt, options, correct_option: key, explanation } }));
      setEditing(false);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save the question.");
    } finally {
      setBusy(false);
    }
  }

  if (!editing)
    return (
      <li className="rounded-xl border border-line p-4">
        <div className="flex items-start justify-between gap-3">
          <p className="min-w-0 whitespace-pre-wrap text-sm font-medium">
            {n}. <CodeText>{q.prompt}</CodeText>
          </p>
          <Button variant="ghost" size="sm" onClick={edit} aria-label={`Edit question ${n}`}>
            <Pencil className="size-4" aria-hidden />
          </Button>
        </div>
        <ul className="mt-2 space-y-1 text-sm">
          {q.options.map((o, i) => (
            <li key={i} className={i === q.correct_option ? "font-medium text-success" : "text-muted"}>
              {i === q.correct_option ? "✓ " : "· "}
              <CodeText>{o}</CodeText>
              {i === q.correct_option && <span className="sr-only"> (correct answer)</span>}
            </li>
          ))}
        </ul>
        {q.explanation && <p className="mt-2 rounded-lg bg-surface px-3 py-2 text-xs text-muted"><CodeText>{q.explanation}</CodeText></p>}
      </li>
    );

  return (
    <li className="rounded-xl border border-brand-200 p-4">
      <form onSubmit={submit} className="space-y-3">
        <Field label={`Question ${n}`} htmlFor={`${group}-prompt`}>
          <Textarea id={`${group}-prompt`} rows={3} required minLength={5} value={prompt} onChange={(e) => setPrompt(e.target.value)} />
        </Field>
        <fieldset className="space-y-2">
          <legend className="text-sm font-medium">Options · choose the correct answer</legend>
          {options.map((o, i) => (
            <div key={i} className="flex items-center gap-2">
              <input
                type="radio"
                name={`${group}-key`}
                id={`${group}-key-${i}`}
                checked={key === i}
                onChange={() => setKey(i)}
                className="size-4 shrink-0 accent-brand-500"
              />
              <label htmlFor={`${group}-key-${i}`} className="sr-only">
                Option {i + 1} is correct
              </label>
              <Input
                aria-label={`Option ${i + 1}`}
                required
                value={o}
                onChange={(e) => setOptions((all) => all.map((x, j) => (j === i ? e.target.value : x)))}
              />
            </div>
          ))}
        </fieldset>
        <Field label="Explanation" htmlFor={`${group}-exp`} optional>
          <Textarea id={`${group}-exp`} rows={2} value={explanation} onChange={(e) => setExplanation(e.target.value)} />
        </Field>
        {error && <Alert>{error}</Alert>}
        <div className="flex gap-2">
          <Button type="submit" loading={busy}>
            Save question
          </Button>
          <Button type="button" variant="ghost" onClick={() => setEditing(false)}>
            Cancel
          </Button>
        </div>
      </form>
    </li>
  );
}
