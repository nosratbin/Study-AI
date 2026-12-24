"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { StatefulButton, type ButtonState } from "@/components/beui/button/stateful";
import { PasswordInput } from "@/components/beui/password-input";
import { Alert, Card, Spinner } from "@/components/ui";
import { ApiError } from "@/lib/api";
import { homeFor, useAuth } from "@/lib/auth";
import { resetPasswordSchema, zodErrors } from "@/lib/validation";

const FLUSH = { label: "px-0", errorMessage: "px-0" };

export default function ResetPasswordPage() {
  const { resetPassword } = useAuth();
  const router = useRouter();
  /** null until the URL has been read, "" when it holds no usable token. */
  const [token, setToken] = useState<string | null>(null);
  const [values, setValues] = useState({ new_password: "", confirm: "" });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState("");
  const [status, setStatus] = useState<ButtonState>("idle");

  // The emailed link carries its token in the #fragment, which the browser never sends to a server; drop it from the
  // address bar and history before using it.
  useEffect(() => {
    const found = new URLSearchParams(window.location.hash.slice(1)).get("token");
    if (found) window.history.replaceState(null, "", window.location.pathname);
    // eslint-disable-next-line react-hooks/set-state-in-effect -- the fragment only exists in the browser
    setToken((t) => found ?? t ?? "");
  }, []);

  function set(key: keyof typeof values) {
    return (v: string) => {
      setValues((s) => ({ ...s, [key]: v }));
      setErrors((s) => ({ ...s, [key]: "" }));
    };
  }

  function showErrors(next: Record<string, string>) {
    setErrors(next);
    document.getElementById(next.new_password ? "new_password" : "confirm")?.focus();
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!token || status === "loading" || status === "success") return;
    setFormError("");
    const parsed = resetPasswordSchema.safeParse(values);
    if (!parsed.success) return showErrors(zodErrors(parsed.error));
    setStatus("loading");
    try {
      const user = await resetPassword(token, parsed.data.new_password);
      setStatus("success");
      router.replace(homeFor(user));
    } catch (err) {
      setStatus("error");
      const fields = err instanceof ApiError ? err.fieldErrors() : {};
      if (err instanceof ApiError && (err.code === "link_invalid" || fields.token)) setToken("");
      else if (fields.new_password) showErrors(fields);
      else setFormError(err instanceof ApiError ? err.message : "Could not save your new password. Try again.");
    }
  }

  if (token === null) return <Card className="p-6 sm:p-8"><Spinner /></Card>;

  if (!token) {
    return (
      <Card className="p-6 sm:p-8">
        <h1 className="text-2xl font-bold tracking-tight">This link doesn&apos;t work any more</h1>
        <p className="mt-2 text-sm text-muted">Reset links work once and expire after a few minutes. Ask for a new one.</p>
        <p className="mt-6 text-sm">
          <Link href="/forgot-password" className="font-semibold text-brand-600 hover:underline">
            Send a new link
          </Link>
        </p>
      </Card>
    );
  }

  return (
    <Card className="p-6 sm:p-8">
      <h1 className="text-2xl font-bold tracking-tight">Choose a new password</h1>
      <p className="mt-1 text-sm text-muted">You&apos;ll be signed in here and signed out on every other device.</p>
      <form onSubmit={onSubmit} noValidate className="mt-6 flex flex-col gap-5">
        {formError && <Alert>{formError}</Alert>}
        <PasswordInput
          id="new_password"
          name="new_password"
          label="New password (at least 8 characters, with a letter and a number)"
          autoComplete="new-password"
          enterKeyHint="next"
          required
          value={values.new_password}
          onChange={set("new_password")}
          error={errors.new_password}
          classNames={FLUSH}
        />
        <PasswordInput
          id="confirm"
          name="confirm"
          label="Confirm new password"
          autoComplete="new-password"
          enterKeyHint="done"
          required
          value={values.confirm}
          onChange={set("confirm")}
          error={errors.confirm}
          classNames={FLUSH}
        />
        <StatefulButton type="submit" size="lg" state={status} loadingText="Saving" successText="Password saved" errorText="Try again" className="w-full">
          Save new password
        </StatefulButton>
      </form>
    </Card>
  );
}
