"use client";

import { Mail } from "lucide-react";
import Link from "next/link";
import { useState, type FormEvent } from "react";
import { StatefulButton, type ButtonState } from "@/components/beui/button/stateful";
import { Input } from "@/components/beui/input";
import { Alert, Card } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { fresh } from "@/lib/fresh";
import { emailSchema } from "@/lib/validation";

function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [fieldError, setFieldError] = useState("");
  const [formError, setFormError] = useState("");
  const [status, setStatus] = useState<ButtonState>("idle");
  const [sentTo, setSentTo] = useState("");

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (status === "loading") return;
    setFormError("");
    const parsed = emailSchema.safeParse(email);
    if (!parsed.success) {
      setFieldError(parsed.error.issues[0].message);
      document.getElementById("email")?.focus();
      return;
    }
    setStatus("loading");
    try {
      await api("/auth/password/forgot", { method: "POST", body: { email: parsed.data } });
      setSentTo(parsed.data);
      setStatus("idle");
    } catch (err) {
      setStatus("error");
      setFormError(err instanceof ApiError ? err.message : "Could not send the link. Try again.");
    }
  }

  return (
    <Card className="p-6 sm:p-8">
      {sentTo ? (
        <div role="status">
          <h1 className="text-2xl font-bold tracking-tight">Check your email</h1>
          <p className="mt-2 text-sm text-muted">
            If <span className="font-medium text-ink">{sentTo}</span> has an account, a link to choose a new password is on its way. Check your
            spam folder too.
          </p>
          <p className="mt-6 text-sm text-muted">
            Nothing after a minute?{" "}
            <button type="button" onClick={() => setSentTo("")} className="font-semibold text-brand-600 hover:underline">
              Send it again
            </button>
          </p>
        </div>
      ) : (
        <>
          <h1 className="text-2xl font-bold tracking-tight">Forgot your password?</h1>
          <p className="mt-1 text-sm text-muted">Enter your email and we&apos;ll send you a link to choose a new one.</p>
          <form onSubmit={onSubmit} noValidate className="mt-6 flex flex-col gap-5">
            {formError && <Alert>{formError}</Alert>}
            <Input
              id="email"
              name="email"
              label="Email"
              type="email"
              autoComplete="username"
              spellCheck={false}
              enterKeyHint="send"
              required
              placeholder="you@example.com"
              leftIcon={<Mail />}
              value={email}
              onChange={(v) => {
                setEmail(v);
                setFieldError("");
              }}
              error={fieldError}
              classNames={{ label: "px-0", errorMessage: "px-0" }}
            />
            <StatefulButton type="submit" size="lg" state={status} loadingText="Sending" errorText="Try again" className="w-full">
              Send link
            </StatefulButton>
          </form>
        </>
      )}
      <p className="mt-6 text-center text-sm text-muted">
        <Link href="/login" className="font-semibold text-brand-600 hover:underline">
          Back to sign in
        </Link>
      </p>
    </Card>
  );
}

export default fresh(ForgotPasswordPage);
