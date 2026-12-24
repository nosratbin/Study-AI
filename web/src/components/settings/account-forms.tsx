"use client";

import { useState, type FormEvent } from "react";
import { PasswordInput } from "@/components/beui/password-input";
import { Alert, Button, Card, Field, Input } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { changePasswordSchema, nameSchema, zodErrors } from "@/lib/validation";

type Message = { tone: "error" | "success"; text: string };

/** Teachers and admins edit their name here; students have it in their profile form. */
export function NameForm({ name, onSaved }: { name: string; onSaved: () => Promise<void> }) {
  const [value, setValue] = useState(name);
  const [error, setError] = useState<string>();
  const [msg, setMsg] = useState<Message | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setMsg(null);
    const parsed = nameSchema.safeParse(value);
    if (!parsed.success) {
      setError(parsed.error.issues[0].message);
      document.getElementById("account_name")?.focus();
      return;
    }
    setBusy(true);
    try {
      await api("/auth/me", { method: "PATCH", body: { full_name: parsed.data } });
      setValue(parsed.data);
      await onSaved();
      setMsg({ tone: "success", text: "Saved." });
    } catch (err) {
      setMsg({ tone: "error", text: err instanceof ApiError ? err.message : "Could not save." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="p-6">
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
        <Field label="Full name" htmlFor="account_name" error={error}>
          <Input id="account_name" name="name" autoComplete="name" required maxLength={120} invalid={!!error} value={value}
            onChange={(e) => { setValue(e.target.value); setError(undefined); }} />
        </Field>
        <Button type="submit" loading={busy}>Save name</Button>
      </form>
    </Card>
  );
}

const EMPTY = { current_password: "", new_password: "", confirm: "" };
const FIELDS = [
  { key: "current_password", label: "Current password", autoComplete: "current-password" },
  { key: "new_password", label: "New password (at least 8 characters, with a letter and a number)", autoComplete: "new-password" },
  { key: "confirm", label: "Confirm new password", autoComplete: "new-password" },
] as const;

export function PasswordForm({ email }: { email: string }) {
  const [values, setValues] = useState(EMPTY);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState<Message | null>(null);
  const [busy, setBusy] = useState(false);

  function showErrors(next: Record<string, string>) {
    setErrors(next);
    const first = FIELDS.find((f) => next[f.key]);
    if (first) document.getElementById(first.key)?.focus();
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setMsg(null);
    const parsed = changePasswordSchema.safeParse(values);
    if (!parsed.success) return showErrors(zodErrors(parsed.error));
    setBusy(true);
    try {
      const { current_password, new_password } = parsed.data;
      await api("/auth/password", { method: "POST", body: { current_password, new_password } });
      setValues(EMPTY);
      setErrors({});
      setMsg({ tone: "success", text: "Password changed. Your other devices have been signed out." });
    } catch (err) {
      const fields = err instanceof ApiError ? err.fieldErrors() : {};
      if (Object.keys(fields).length) showErrors(fields);
      else setMsg({ tone: "error", text: err instanceof ApiError ? err.message : "Could not change your password." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="p-6">
      <h2 className="text-lg font-semibold">Change password</h2>
      <p className="mt-1 text-sm text-muted">This device stays signed in. Every other device is signed out.</p>
      <form onSubmit={onSubmit} className="mt-4 space-y-4" noValidate>
        {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
        {/* Tells password managers which account the new password belongs to. */}
        <input type="text" name="username" autoComplete="username" value={email} readOnly hidden />
        {FIELDS.map(({ key, label, autoComplete }) => (
          <PasswordInput key={key} id={key} name={key} label={label} autoComplete={autoComplete} required
            value={values[key]} error={errors[key]} classNames={{ label: "px-0", errorMessage: "px-0" }}
            onChange={(v) => { setValues((s) => ({ ...s, [key]: v })); setErrors((s) => ({ ...s, [key]: "" })); }} />
        ))}
        <Button type="submit" loading={busy}>Change password</Button>
      </form>
    </Card>
  );
}
