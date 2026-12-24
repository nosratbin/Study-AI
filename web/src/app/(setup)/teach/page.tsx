"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { BadgeCheck, Building2, Clock, ShieldAlert } from "lucide-react";
import { RequireAuth } from "@/components/layout/app-shell";
import { OTPInput, type OTPStatus } from "@/components/beui/otp-input";
import { Alert, Button, ButtonLink, Card, Field, Input, LoadError, Logo, Spinner, Textarea } from "@/components/ui";
import { Combobox } from "@/components/ui/combobox";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { institutionSearch } from "@/lib/edu-directory";
import { fresh } from "@/lib/fresh";
import { formatDay, type InstitutionMe, type TeacherApplicationState } from "@/lib/types";
import { useApi } from "@/lib/use-api";
import { useUnsaved } from "@/lib/use-unsaved";
import { teacherApplicationSchema, zodErrors } from "@/lib/validation";

type Application = NonNullable<TeacherApplicationState["application"]>;
type Update = (s: TeacherApplicationState) => void;

const searchInstitutions = institutionSearch("");
const message = (e: unknown, fallback: string) => (e instanceof ApiError ? e.message : fallback);

function TeachPage() {
  return (
    <RequireAuth allowIncompleteOnboarding>
      <div className="flex min-h-screen flex-col items-center px-4 py-10">
        <Logo className="mb-8 h-12" />
        <main className="w-full max-w-2xl space-y-6">
          <Teach />
        </main>
      </div>
    </RequireAuth>
  );
}

export default fresh(TeachPage);

function Teach() {
  const { user } = useAuth();
  const state = useApi<TeacherApplicationState>(user ? "/teacher-application" : null);
  if (state.error) return <LoadError message={state.error.message} onRetry={state.reload} />;
  if (!user || !state.data) return <Spinner />;
  const { verified, blocked, application: a } = state.data;

  return (
    <>
      {!verified && !user.is_guest && <StaffInvites />}
      {verified ? (
        <Notice icon={<BadgeCheck />} title="Your teacher account is verified">
          <p>You can see student progress, write courses and review projects.</p>
          <ButtonLink href="/dashboard" size="sm">Go to your dashboard</ButtonLink>
        </Notice>
      ) : blocked ? (
        <Notice icon={<ShieldAlert />} title="This account can't apply">
          <p>{blocked}</p>
          <div className="flex flex-wrap gap-2">
            <ButtonLink href="/dashboard" size="sm">Go to your dashboard</ButtonLink>
            <ButtonLink href="/contact" size="sm" variant="secondary">Contact us</ButtonLink>
          </div>
        </Notice>
      ) : a?.status === "pending" ? (
        <Waiting a={a} onChange={state.setData} />
      ) : (
        <ApplyForm previous={a} onSent={state.setData} />
      )}
      {!verified && !blocked && (
        <p className="text-center text-sm text-muted">
          <Link href="/dashboard" className="font-semibold text-brand-600 hover:underline">
            {user.role === "student" ? "Use IccheGhuri as a student for now" : "Back to your dashboard"}
          </Link>
        </p>
      )}
    </>
  );
}

function Notice({ icon, title, children }: { icon: React.ReactNode; title: string; children: React.ReactNode }) {
  return (
    <Card className="flex gap-4 p-6 sm:p-8">
      <span className="mt-0.5 shrink-0 text-brand-600 [&>svg]:size-6" aria-hidden>{icon}</span>
      <div className="min-w-0 space-y-3 text-sm text-muted">
        <h1 className="text-xl font-bold tracking-tight text-ink">{title}</h1>
        {children}
      </div>
    </Card>
  );
}

// ---------- a verified institution invited this person as staff ----------

function StaffInvites() {
  const { user, reload } = useAuth();
  const router = useRouter();
  const me = useApi<InstitutionMe>("/institution/me");
  const [confirming, setConfirming] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const invites = me.data?.invites.filter((i) => i.role !== "student") ?? [];
  if (!invites.length) return null; // optional extra: if it doesn't load, the form below still works

  async function accept(id: string) {
    setBusy(true);
    setError(null);
    try {
      await api(`/institution/invites/${id}/accept`, { method: "POST", body: { become_teacher: true } });
      await reload(); // the account may be a teacher account now
      router.push("/institution");
    } catch (e) {
      setError(message(e, "Could not accept the invite."));
      setBusy(false);
    }
  }

  return (
    <Card className="p-6">
      <h2 className="flex items-center gap-2 font-semibold"><Building2 className="size-4 text-brand-500" aria-hidden /> Your institution invited you</h2>
      {error && <div className="mt-3"><Alert>{error}</Alert></div>}
      <ul className="mt-2 divide-y divide-line">
        {invites.map((i) => (
          <li key={i.id} className="space-y-3 py-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span>
                <span className="block font-medium">{i.institution.name}</span>
                <span className="text-sm text-muted">as {i.role === "admin" ? "its admin" : "a teacher"}</span>
              </span>
              {confirming !== i.id && (
                <Button size="sm" loading={busy} onClick={() => (user?.role === "student" ? setConfirming(i.id) : accept(i.id))}>Accept</Button>
              )}
            </div>
            {confirming === i.id && (
              <div className="space-y-3 rounded-xl border border-line bg-surface p-4 text-sm">
                <p>
                  This turns your student account into a <strong>teacher account</strong>, for adults who work there. You&apos;ll see the course progress and
                  test scores of this institution&apos;s students. Your own courses and certificates are kept, but student pages close.
                </p>
                <div className="flex flex-wrap gap-2">
                  <Button size="sm" loading={busy} onClick={() => accept(i.id)}>Yes, make it a teacher account</Button>
                  <Button size="sm" variant="ghost" disabled={busy} onClick={() => setConfirming(null)}>Cancel</Button>
                </div>
              </div>
            )}
          </li>
        ))}
      </ul>
    </Card>
  );
}

// ---------- waiting for a decision ----------

function Waiting({ a, onChange }: { a: Application; onChange: Update }) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function withdraw() {
    setBusy(true);
    setError(null);
    try {
      onChange(await api<TeacherApplicationState>("/teacher-application/withdraw", { method: "POST" }));
    } catch (e) {
      setError(message(e, "Could not withdraw it."));
      setBusy(false);
    }
  }

  return (
    <>
      {a.work_email && !a.work_email_verified && <WorkEmailCode a={a} onChange={onChange} />}
      <Notice icon={<Clock />} title="We're checking your application">
        <p>Sent {formatDay(a.created_at)}. One of our admins confirms that you teach there, then you get an email and a notification.</p>
        <dl className="grid gap-x-4 gap-y-1 sm:grid-cols-[8rem_minmax(0,1fr)]">
          {[
            ["Institution", a.institution],
            ["Position", a.position],
            ["Subjects", a.subjects.join(", ")],
            ["Work email", a.work_email && `${a.work_email} (${a.work_email_verified ? "confirmed" : "not confirmed yet"})`],
            ["Staff page", a.proof_url],
            ["EIIN", a.eiin],
          ].map(([k, v]) => v && (
            <div key={k} className="contents">
              <dt className="text-muted">{k}</dt>
              <dd className="mb-1 break-words text-ink sm:mb-0">{v}</dd>
            </div>
          ))}
        </dl>
        {error && <Alert>{error}</Alert>}
        {confirming ? (
          <div className="flex flex-wrap items-center gap-2">
            <span>Withdraw this application?</span>
            <Button size="sm" variant="danger" loading={busy} onClick={withdraw}>Withdraw</Button>
            <Button size="sm" variant="ghost" disabled={busy} onClick={() => setConfirming(false)}>Keep it</Button>
          </div>
        ) : (
          <Button size="sm" variant="secondary" onClick={() => setConfirming(true)}>Withdraw or change it</Button>
        )}
      </Notice>
    </>
  );
}

function WorkEmailCode({ a, onChange }: { a: Application; onChange: Update }) {
  const [code, setCode] = useState("");
  const [status, setStatus] = useState<OTPStatus>("idle");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState<"check" | "send" | null>(null);
  const [wait, setWait] = useState(a.resend_after);

  const counting = wait > 0;
  useEffect(() => {
    if (!counting) return;
    const t = setInterval(() => setWait((s) => Math.max(0, s - 1)), 1000);
    return () => clearInterval(t);
  }, [counting]);

  async function check(value: string) {
    if (busy) return;
    if (!/^\d{6}$/.test(value)) {
      setStatus("error");
      setError("Enter the 6-digit code from the email.");
      return;
    }
    setBusy("check");
    setNotice("");
    try {
      onChange(await api<TeacherApplicationState>("/teacher-application/code", { method: "POST", body: { code: value } }));
    } catch (e) {
      setStatus("error");
      setError(message(e, "Could not check the code. Try again."));
      setBusy(null);
    }
  }

  async function resend() {
    setBusy("send");
    setError("");
    setStatus("idle");
    try {
      const next = await api<TeacherApplicationState>("/teacher-application/code/resend", { method: "POST" });
      setWait(next.application?.resend_after ?? 0);
      setCode("");
      setNotice("A new code is on its way.");
    } catch (e) {
      setStatus("error");
      setError(message(e, "Could not send a new code. Try again."));
    } finally {
      setBusy(null);
    }
  }

  return (
    <Card className="p-6 sm:p-8">
      <h2 className="text-lg font-bold tracking-tight">Confirm your work email</h2>
      <p id="work-code-hint" className="mt-1 text-sm text-muted">
        We sent a 6-digit code to <span className="break-all font-medium text-ink">{a.work_email}</span>. Check the spam folder too.
      </p>
      <form className="mt-5 flex flex-col gap-4" noValidate onSubmit={(e) => { e.preventDefault(); void check(code); }}>
        {notice && <p className="text-sm text-muted" role="status">{notice}</p>}
        <OTPInput
          name="work-code"
          label="Code"
          aria-describedby="work-code-hint"
          value={code}
          onChange={(v) => {
            setCode(v);
            if (status === "error") setStatus("idle");
          }}
          onComplete={(v) => void check(v)}
          status={status}
          errorMessage={error}
          disabled={busy === "check"}
        />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Button type="submit" loading={busy === "check"}>Confirm email</Button>
          {counting ? (
            <span className="text-sm tabular-nums text-muted">New code in {Math.floor(wait / 60)}:{String(wait % 60).padStart(2, "0")}</span>
          ) : (
            <Button type="button" variant="ghost" size="sm" loading={busy === "send"} onClick={resend}>Send a new code</Button>
          )}
        </div>
      </form>
    </Card>
  );
}

// ---------- the form ----------

function ApplyForm({ previous: p, onSent }: { previous: Application | null; onSent: Update }) {
  const [form, setForm] = useState({
    institution: p?.institution ?? "", position: p?.position ?? "", subjects: p?.subjects.join(", ") ?? "", work_email: p?.work_email ?? "",
    proof_url: p?.proof_url ?? "", eiin: p?.eiin ?? "", note: p?.note ?? "", is_adult: false,
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const { touch, clear } = useUnsaved("Leave without sending your application?");
  const formRef = useRef<HTMLFormElement>(null);

  // The button is at the bottom of a long form: go to the first field that needs a change.
  useEffect(() => {
    if (Object.keys(errors).length) formRef.current?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();
  }, [errors]);

  const set = <K extends keyof typeof form>(k: K, v: (typeof form)[K]) => {
    touch();
    setForm((f) => ({ ...f, [k]: v }));
  };

  async function submit(e: FormEvent) {
    e.preventDefault();
    setFormError(null);
    const parsed = teacherApplicationSchema.safeParse(form);
    if (!parsed.success) {
      setErrors(zodErrors(parsed.error));
      setFormError("Check the marked fields.");
      return;
    }
    setErrors({});
    setBusy(true);
    try {
      const next = await api<TeacherApplicationState>("/teacher-application", { method: "POST", body: parsed.data });
      clear();
      onSent(next);
    } catch (err) {
      setFormError(message(err, "Could not send your application."));
      if (err instanceof ApiError) setErrors(err.fieldErrors());
      setBusy(false);
    }
  }

  return (
    <Card className="p-6 sm:p-8">
      <h1 className="text-xl font-bold tracking-tight">Apply as a teacher</h1>
      <p className="mt-1 text-sm text-muted">
        Verified teachers see student progress, write courses and review projects, so a person on our team checks every application.
      </p>
      {p?.status === "rejected" && (
        <div className="mt-5">
          <Alert tone="info">
            <span><strong>Your last application needs a change.</strong> {p.reason}</span>
          </Alert>
        </div>
      )}
      <form ref={formRef} onSubmit={submit} noValidate className="mt-6 space-y-5">
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="School / college / university" htmlFor="institution" error={errors.institution}>
            <Combobox id="institution" placeholder="Dhaka College" value={form.institution} invalid={!!errors.institution} search={searchInstitutions}
              onChange={(v) => set("institution", v)} />
          </Field>
          <Field label="Your position" htmlFor="position" error={errors.position}>
            <Input id="position" maxLength={120} placeholder="Lecturer, ICT" value={form.position} invalid={!!errors.position}
              onChange={(e) => set("position", e.target.value)} />
          </Field>
        </div>
        <Field label="Subjects you teach" htmlFor="subjects" error={errors.subjects} hint="Separate them with commas.">
          <Input id="subjects" placeholder="ICT, Python" value={form.subjects} invalid={!!errors.subjects} onChange={(e) => set("subjects", e.target.value)} />
        </Field>

        <fieldset className="space-y-4 rounded-xl border border-line px-4 pb-4 sm:px-5 sm:pb-5" aria-describedby="evidence-help">
          <legend className="px-1 font-semibold">How can we check?</legend>
          <p id="evidence-help" className="text-sm text-muted">Fill in at least one. More makes it faster. Please don&apos;t send ID cards or certificates.</p>
          {errors.evidence && <Alert>{errors.evidence}</Alert>}
          <Field label="Work email" htmlFor="work_email" optional error={errors.work_email} hint="The address your institution gave you. We send it a code.">
            <Input id="work_email" type="email" autoComplete="off" spellCheck={false} maxLength={320} placeholder="you@college.edu.bd" value={form.work_email}
              invalid={!!(errors.work_email || errors.evidence)} onChange={(e) => set("work_email", e.target.value)} />
          </Field>
          <Field label="Staff page with your name" htmlFor="proof_url" optional error={errors.proof_url} hint="A page on your institution's own website.">
            <Input id="proof_url" type="url" inputMode="url" maxLength={500} placeholder="https://college.edu.bd/teachers" value={form.proof_url}
              invalid={!!errors.proof_url} onChange={(e) => set("proof_url", e.target.value)} />
          </Field>
          <Field label="Institution's EIIN" htmlFor="eiin" optional error={errors.eiin} hint="The 6-digit government number. We use it to find the official phone number and call.">
            <Input id="eiin" inputMode="numeric" maxLength={6} placeholder="6 digits" value={form.eiin} invalid={!!errors.eiin}
              onChange={(e) => set("eiin", e.target.value.replace(/\D/g, ""))} />
          </Field>
        </fieldset>

        <Field label="Anything else" htmlFor="note" optional error={errors.note}>
          <Textarea id="note" rows={3} maxLength={1000} placeholder="Who at your institution can confirm this?" value={form.note}
            invalid={!!errors.note} onChange={(e) => set("note", e.target.value)} />
        </Field>
        <div>
          <label className="flex items-start gap-3 text-sm">
            <input type="checkbox" className="mt-0.5 size-4 accent-brand-500" checked={form.is_adult} onChange={(e) => set("is_adult", e.target.checked)}
              aria-invalid={!!errors.is_adult || undefined} aria-describedby={errors.is_adult ? "is_adult-error" : undefined} />
            <span>I&apos;m 18 or older, I teach at this institution, and what I wrote is true.</span>
          </label>
          {errors.is_adult && <p id="is_adult-error" className="mt-1 text-sm text-danger" role="alert">{errors.is_adult}</p>}
        </div>
        {formError && <Alert>{formError}</Alert>}
        <Button type="submit" loading={busy}>Send application</Button>
      </form>
    </Card>
  );
}
