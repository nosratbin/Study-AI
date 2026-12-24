/** Client-side validation mirroring the backend rules (the backend remains authoritative). */
import { z } from "zod";

const password = z
  .string()
  .min(8, "Use at least 8 characters")
  .refine((v) => new TextEncoder().encode(v).length <= 72, "Password is too long")
  .refine((v) => /[A-Za-z]/.test(v) && /\d/.test(v), "Include at least one letter and one number");

/** Same rule and wording as the backend `reject_alias`: name+tag@domain is another door into one inbox. */
export const EMAIL_ALIAS_MESSAGE = "Email aliases with + aren't allowed. Use your main email address";

export const emailSchema = z.string().trim().toLowerCase().pipe(z.email("Enter a valid email address"));

export const nameSchema = z
  .string()
  .transform((v) => v.trim().replace(/\s+/g, " "))
  .pipe(z.string().min(2, "Enter your full name").max(120));

export const registerSchema = z
  .object({
  full_name: nameSchema,
  email: emailSchema.refine((v) => !v.split("@")[0].includes("+"), EMAIL_ALIAS_MESSAGE),
  password,
  confirm: z.string().min(1, "Confirm your password"),
})
  .refine((v) => v.password === v.confirm, { path: ["confirm"], message: "Passwords don't match" });

const newPassword = z.object({ new_password: password, confirm: z.string().min(1, "Confirm your new password") });
const samePassword = (v: { new_password: string; confirm: string }) => v.new_password === v.confirm;
const mismatch = { path: ["confirm"], message: "Passwords don't match" };

export const resetPasswordSchema = newPassword.refine(samePassword, mismatch);

export const changePasswordSchema = newPassword
  .extend({ current_password: z.string().min(1, "Enter your current password") })
  .refine(samePassword, mismatch);

export const loginSchema = z.object({
  email: z.string().trim().pipe(z.email("Enter a valid email address")),
  password: z.string().min(1, "Enter your password"),
});

export const MIN_AGE = 8;

export function onboardingSchema(currentYear = new Date().getUTCFullYear()) {
  return z
    .object({
      education_level: z.enum(["school", "college", "university"], { error: "Choose your level" }),
      institution: z.string().trim().max(200).optional(),
      class_or_year: z.string().trim().max(50).optional(),
      district: z.string().trim().max(80).optional(),
      birth_year: z.coerce
        .number({ error: "Enter your birth year" })
        .int()
        .min(1950, "Enter a valid year")
        .max(currentYear - MIN_AGE, `IccheGhuri is for students aged ${MIN_AGE}+`),
      preferred_language: z.enum(["en", "bn"]),
      interests: z.array(z.string()).max(15),
      goals: z.string().trim().max(1000).optional(),
      guardian_consent: z.boolean(),
    })
    .refine((v) => !isMinor(v.birth_year, currentYear) || v.guardian_consent, {
      path: ["guardian_consent"],
      message: "A parent or guardian must agree before you continue",
    });
}

/** Same conservative rule as the backend: anyone who may still be 17 is treated as a minor. */
export function isMinor(birthYear: number, currentYear = new Date().getUTCFullYear()): boolean {
  return currentYear - birthYear <= 18;
}

// Same list and rule as PERSONAL_DOMAINS in backend/app/schemas/teachers.py: these addresses say nothing about where someone works.
const PERSONAL_DOMAINS = new Set([
  "gmail.com", "googlemail.com", "ymail.com", "rocketmail.com", "outlook.com", "hotmail.com", "live.com", "msn.com", "icloud.com",
  "me.com", "proton.me", "protonmail.com", "aol.com", "mail.com", "gmx.com", "zoho.com", "yandex.com",
]);
const personal = (email: string) => {
  const domain = email.split("@")[1];
  return PERSONAL_DOMAINS.has(domain) || domain.startsWith("yahoo.");
};

/** Mirrors `TeacherApplicationIn`. The form keeps subjects as one comma-separated text. */
export const teacherApplicationSchema = z
  .object({
    institution: z.string().trim().min(2, "Enter your institution").max(200),
    position: z.string().trim().min(2, "Enter your position").max(120),
    subjects: z
      .string()
      .transform((v) => v.split(",").map((s) => s.trim()).filter((s, i, all) => s && all.findIndex((x) => x.toLowerCase() === s.toLowerCase()) === i))
      .pipe(z.array(z.string()).min(1, "Add at least one subject").max(8, "Add up to 8 subjects")
        .refine((l) => l.every((s) => s.length >= 2 && s.length <= 60), "Each subject needs 2 to 60 characters")),
    work_email: z.string().trim().toLowerCase().superRefine((v, ctx) => {
      if (!v) return;
      if (!z.email().safeParse(v).success) ctx.addIssue("Enter a valid email address");
      else if (v.split("@")[0].includes("+")) ctx.addIssue(EMAIL_ALIAS_MESSAGE);
      else if (personal(v)) ctx.addIssue("Use the address your institution gave you, or leave this empty");
    }),
    proof_url: z.string().trim().max(500).refine((v) => !v || z.url({ protocol: /^https$/ }).safeParse(v).success, "Use a full https:// link"),
    eiin: z.string().trim().regex(/^(\d{6})?$/, "An EIIN has 6 digits"),
    note: z.string().trim().max(1000),
    is_adult: z.literal(true, { error: "Teacher accounts are for adults who teach" }),
  })
  .refine((v) => v.work_email || v.proof_url || v.eiin, {
    path: ["evidence"],
    message: "Give us at least one thing to check: a work email, a staff page or your institution's EIIN",
    when: () => true, // show it together with the other fields' errors, not after they are fixed
  });

export const contactSchema = z.object({
  name: z.string().trim().min(2, "Enter your name").max(120),
  email: z.string().trim().pipe(z.email("Enter a valid email address")),
  subject: z.string().trim().min(2, "Add a subject").max(200),
  message: z.string().trim().min(10, "Message should be at least 10 characters").max(5000),
});

export function zodErrors(err: z.ZodError): Record<string, string> {
  const out: Record<string, string> = {};
  for (const issue of err.issues) {
    const key = issue.path.join(".");
    if (!out[key]) out[key] = issue.message;
  }
  return out;
}
