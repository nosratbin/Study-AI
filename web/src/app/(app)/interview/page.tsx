"use client";

import { useEffect, useState } from "react";
import { Mic } from "lucide-react";
import { Alert, Button, Card, Field, LoadError, PageHeader, Select, Spinner, Textarea } from "@/components/ui";
import { ProLocked } from "@/components/billing/pro-locked";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import type { CareerCard, InterviewReply, InterviewTurn } from "@/lib/types";

export default function InterviewPage() {
  const careers = useApi<CareerCard[]>("/careers");
  const [slug, setSlug] = useState("");
  const [turns, setTurns] = useState<InterviewTurn[]>([]);
  const [reply, setReply] = useState<InterviewReply | null>(null);
  const [answer, setAnswer] = useState("");
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => () => setError(null), []); // leaving clears the plan lock, so an upgrade shows on return

  const selected = slug || careers.data?.[0]?.slug || "";

  async function send(next: InterviewTurn[], finish = false) {
    setBusy(true);
    setError(null);
    try {
      const r = await api<InterviewReply>("/coach/interview", { method: "POST", body: { career_slug: selected, turns: next, finish } });
      setTurns(r.question ? [...next, { role: "interviewer", content: r.question }] : next);
      setReply(r);
      setAnswer("");
    } catch (e) {
      setError(e instanceof ApiError ? e : new ApiError(0, "network", "Could not reach the interviewer. Please try again."));
    } finally {
      setBusy(false);
    }
  }

  if (error?.code === "plan_required") return <ProLocked title="AI mock interview" />;
  if (careers.error) return <LoadError message={careers.error.message} onRetry={careers.reload} />;
  if (!careers.data) return <Spinner label="Loading careers…" />;

  const started = turns.length > 0;
  const answered = turns.filter((t) => t.role === "student").length;
  const withAnswer: InterviewTurn[] = [...turns, { role: "student", content: answer.trim() }];
  const feedback = reply?.feedback;
  return (
    <div className="space-y-6 animate-fade-up">
      <PageHeader title="AI mock interview" subtitle="Practise a 5-question interview for an entry-level role, then get feedback. Nothing is saved or scored." />
      {error && <Alert>{error.message}</Alert>}

      {!started ? (
        <Card className="space-y-4">
          <Field label="Role to practise for" htmlFor="career">
            <Select id="career" value={selected} onChange={(e) => setSlug(e.target.value)}>
              {careers.data.map((c) => (
                <option key={c.slug} value={c.slug}>{c.title}</option>
              ))}
            </Select>
          </Field>
          <Button onClick={() => send([])} loading={busy} disabled={!selected}>
            <Mic className="size-4" aria-hidden /> Start interview
          </Button>
        </Card>
      ) : (
        <>
          <Card as="section">
            <h2 className="font-semibold">{reply?.career_title}</h2>
            <ol className="mt-3 space-y-3" aria-live="polite">
              {turns.map((t, i) => (
                <li key={i} className={t.role === "interviewer" ? "rounded-card bg-muted-bg p-3" : "rounded-card border border-line p-3"}>
                  <p className="text-xs font-medium text-muted">{t.role === "interviewer" ? "Interviewer" : "You"}</p>
                  <p className="mt-1 whitespace-pre-wrap text-sm">{t.content}</p>
                </li>
              ))}
            </ol>
          </Card>

          {feedback ? (
            <Card as="section" className="space-y-4">
              <h2 className="font-semibold">Feedback</h2>
              <p className="text-sm">{feedback.overall}</p>
              {([["What went well", feedback.strengths], ["What to improve", feedback.improvements], ["Tips for next time", feedback.tips]] as const).map(
                ([h, items]) =>
                  items.length ? (
                    <div key={h}>
                      <p className="text-sm font-medium">{h}</p>
                      <ul className="mt-1 list-disc space-y-1 pl-5 text-sm">{items.map((t, i) => <li key={i}>{t}</li>)}</ul>
                    </div>
                  ) : null,
              )}
              <p className="text-xs text-muted">{feedback.disclaimer}</p>
              <Button variant="secondary" onClick={() => { setTurns([]); setReply(null); }}>Practise again</Button>
            </Card>
          ) : (
            <Card>
              <form
                className="space-y-3"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (answer.trim()) send(withAnswer);
                }}
              >
                <Field label="Your answer" htmlFor="answer" hint={`Question ${answered + 1} of 5`}>
                  <Textarea id="answer" rows={4} maxLength={2000} required value={answer} onChange={(e) => setAnswer(e.target.value)} />
                </Field>
                <div className="flex flex-wrap gap-3">
                  <Button type="submit" loading={busy}>Send answer</Button>
                  {answered > 0 && (
                    <Button type="button" variant="secondary" disabled={busy} onClick={() => send(answer.trim() ? withAnswer : turns.slice(0, -1), true)}>
                      Finish and get feedback
                    </Button>
                  )}
                </div>
              </form>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
