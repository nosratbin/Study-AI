"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { flushSync } from "react-dom";
import clsx from "clsx";
import { ArrowLeft, ArrowRight, CheckCircle2, ClipboardCheck, PartyPopper, XCircle } from "lucide-react";
import { CodeText } from "@/components/learning/code-text";
import { Alert, Badge, Button, ButtonLink, Card, EmptyState, LoadError, PageHeader, Progress, Spinner } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { fresh } from "@/lib/fresh";
import { topicLabel } from "@/lib/topics";
import { useApi } from "@/lib/use-api";
import { dhakaToday, type ReviewAnswer, type ReviewCard, type ReviewDeck } from "@/lib/types";

const STEPS = 5; // right answers in a row that make a question "learned" (backend services/review.py)

/** "tomorrow", "in 7 days": how far away a Dhaka date is. */
function when(day: string) {
  const days = Math.round((Date.parse(day) - Date.parse(dhakaToday())) / 86_400_000);
  return new Intl.RelativeTimeFormat("en", { numeric: "auto" }).format(days, "day");
}

function ReviewPage() {
  const { data, error, reload, setData } = useApi<ReviewDeck>("/review");
  const [result, setResult] = useState<{ card: ReviewCard; picked: number; answer: ReviewAnswer } | null>(null);
  const [score, setScore] = useState({ done: 0, right: 0 });
  const [busy, setBusy] = useState<number | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const question = useRef<HTMLHeadingElement>(null);
  const panel = useRef<HTMLDivElement>(null);

  if (error) return <LoadError message={error.message} onRetry={reload} />;
  if (!data) return <Spinner label="Loading your questions…" />;

  const card = result?.card ?? data.cards[0];

  async function choose(option: number) {
    setBusy(option);
    setProblem(null);
    try {
      const answer = await api<ReviewAnswer>(`/review/${card.question_id}/answer`, { method: "POST", body: { option } });
      setResult({ card, picked: option, answer });
      setScore((s) => ({ done: s.done + 1, right: s.right + Number(answer.is_correct) }));
      setData((d) => {
        if (!d) return d;
        const learned = answer.due_on === null;
        const next = [d.next_due, answer.due_on].filter((x) => x !== null).sort()[0] ?? null;
        return { ...d, due: d.due - 1, learning: d.learning - Number(learned), learned: d.learned + Number(learned), next_due: next, cards: d.cards.filter((c) => c.question_id !== card.question_id) };
      });
    } catch (e) {
      setProblem(e instanceof ApiError ? e.message : "Could not check your answer. Please try again.");
      if (e instanceof ApiError && e.status === 404) reload(); // answered in another tab
    } finally {
      setBusy(null);
    }
  }

  function next() {
    if (data && !data.cards.length && data.due > 0) reload(); // the next batch
    flushSync(() => setResult(null));
    (question.current ?? panel.current)?.focus(); // no question left: the panel that says so
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6 animate-fade-up">
      <Link href="/assessment" className="inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink">
        <ArrowLeft className="size-4" aria-hidden /> All assessments
      </Link>
      <PageHeader title="Review your mistakes" subtitle="Questions you missed in topic tests come back after 1, 3, 7 and 14 days, until you get them right five times in a row. This is practice, so your scores don't change." />

      {score.done + data.due > 0 && (
        <div className="space-y-2">
          <div className="flex flex-wrap justify-between gap-x-4 text-sm text-muted">
            <span>{data.due > 0 ? `${data.due} left today` : "Done for today"}</span>
            <span>{score.done > 0 && `${score.right} of ${score.done} right`}</span>
          </div>
          <Progress value={Math.round((100 * score.done) / (score.done + data.due))} label="Today's review" />
        </div>
      )}

      {problem && <Alert>{problem}</Alert>}

      <div ref={panel} tabIndex={-1} className="outline-none!">
      {card ? (
        <Card as="section">
          <div className="flex flex-wrap gap-2">
            <Badge tone="brand">{topicLabel(card.topic_tag)}</Badge>
            <Badge>{card.assessment_title}</Badge>
            {card.step > 0 && !result && <Badge tone="success">{card.step} of {STEPS} right so far</Badge>}
          </div>
          <h2 ref={question} tabIndex={-1} className="mt-4 text-lg font-semibold whitespace-pre-wrap outline-none!">
            <CodeText>{card.prompt}</CodeText>
          </h2>
          <div className="mt-4 grid gap-2" role="group" aria-label="Answers">
            {card.options.map((opt, i) => {
              const picked = result?.picked === i;
              return (
                <button
                  key={i}
                  type="button"
                  disabled={busy !== null || !!result}
                  onClick={() => choose(i)}
                  className={clsx(
                    "flex min-h-11 items-center gap-2 rounded-xl border px-3.5 py-2.5 text-left text-sm transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500",
                    !result && (busy === i ? "border-brand-500 bg-brand-50" : "border-line enabled:hover:border-brand-200 enabled:hover:bg-brand-50"),
                    result && !picked && "border-line opacity-60",
                    picked && (result.answer.is_correct ? "border-success/30 bg-success-50 text-success" : "border-danger/30 bg-danger-50 text-danger"),
                  )}
                >
                  {picked && (result.answer.is_correct ? <CheckCircle2 className="size-4 shrink-0" aria-hidden /> : <XCircle className="size-4 shrink-0" aria-hidden />)}
                  <span className="min-w-0"><CodeText>{opt}</CodeText></span>
                  {picked && <span className="sr-only">(your answer)</span>}
                </button>
              );
            })}
          </div>
          <div role="status">
            {result && (
              <div className="mt-4 rounded-xl bg-surface px-4 py-3 text-sm">
                <p className={clsx("font-semibold", result.answer.is_correct ? "text-success" : "text-danger")}>
                  {result.answer.is_correct ? "Right!" : "Not quite."}{" "}
                  <span className="font-normal text-muted">
                    {result.answer.due_on ? `This question comes back ${when(result.answer.due_on)}.` : "Five in a row: you've learned this one."}
                  </span>
                </p>
                {result.answer.explanation && <p className="mt-1.5"><CodeText>{result.answer.explanation}</CodeText></p>}
              </div>
            )}
          </div>
          {result && (
            <Button className="mt-4 w-full sm:w-auto" onClick={next} autoFocus>
              {data.due > 0 ? "Next question" : "Finish"} <ArrowRight className="size-4" aria-hidden />
            </Button>
          )}
        </Card>
      ) : data.due > 0 ? (
        <Spinner label="Loading more questions…" />
      ) : data.learning + data.learned === 0 ? (
        <EmptyState icon={<ClipboardCheck className="size-7" />} title="Nothing to review yet">
          <p>Take a topic test. Any question you miss will wait for you here.</p>
          <ButtonLink href="/assessment" size="sm" className="mt-3">Choose a test</ButtonLink>
        </EmptyState>
      ) : (
        <EmptyState icon={<PartyPopper className="size-7" />} title={data.learning ? "All caught up" : "Every missed question is learned"}>
          {data.next_due && <p>Your next question comes back {when(data.next_due)}.</p>}
          <ButtonLink href="/assessment" size="sm" variant="secondary" className="mt-3">Take another test</ButtonLink>
        </EmptyState>
      )}
      </div>

      {data.learning + data.learned > 0 && (
        <p className="text-center text-sm text-muted">
          {data.learning} still coming back · {data.learned} learned
        </p>
      )}
    </div>
  );
}

export default fresh(ReviewPage);
