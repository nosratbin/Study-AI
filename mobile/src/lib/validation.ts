/** Client-side validation mirroring the backend rules (the backend remains authoritative). Keep in sync with web/src/lib/validation.ts. */
import { z } from "zod";
import { addDays, TASK_DAYS_AHEAD, TASK_DAYS_BACK } from "@/components/planner/calendar";

const password = z
  .string()
  .min(8, "Use at least 8 characters")
  .refine((v) => new TextEncoder().encode(v).length <= 72, "Password is too long")
  .refine((v) => /[A-Za-z]/.test(v) && /\d/.test(v), "Include at least one letter and one number");

/** Same rule and wording as the backend `reject_alias`: name+tag@domain is another door into one inbox. */
export const EMAIL_ALIAS_MESSAGE = "Email aliases with + aren't allowed. Use your main email address";

export const registerSchema = z
  .object({
  full_name: z
    .string()
    .transform((v) => v.trim().replace(/\s+/g, " "))
    .pipe(z.string().min(2, "Enter your full name").max(120)),
  email: z
    .string()
    .trim()
    .toLowerCase()
    .pipe(z.email("Enter a valid email address"))
    .refine((v) => !v.split("@")[0].includes("+"), EMAIL_ALIAS_MESSAGE),
  password,
  confirm: z.string().min(1, "Confirm your password"),
})
  .refine((v) => v.password === v.confirm, { path: ["confirm"], message: "Passwords don't match" });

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

export const contactSchema = z.object({
  name: z.string().trim().min(2, "Enter your name").max(120),
  email: z.string().trim().pipe(z.email("Enter a valid email address")),
  subject: z.string().trim().min(2, "Add a subject").max(200),
  message: z.string().trim().min(10, "Message should be at least 10 characters").max(5000),
});

/** Mirrors the planner's TaskIn and `_check_due` (60 days back, 366 ahead). `today` is the Bangladesh calendar day. */
export function taskSchema(today: string) {
  return z.object({
    title: z.string().trim().min(2, "Use at least 2 characters").max(200),
    due_on: z.string().refine((d) => d >= addDays(today, -TASK_DAYS_BACK) && d <= addDays(today, TASK_DAYS_AHEAD), "Pick a date within the next year."),
    planned_minutes: z.coerce.number({ error: "Enter 5 to 480 minutes" }).int("Use whole minutes").min(5, "Enter 5 to 480 minutes").max(480, "Enter 5 to 480 minutes"),
    start_time: z.string().nullable(),
  });
}

/** Mirrors the backend's SupportRequestIn. A phone number is only sent when the student chose phone. */
export const supportRequestSchema = z
  .object({
    topic: z.enum(["stress", "study_pressure", "relationships", "feeling_low", "other"]),
    message: z.string().trim().min(10, "Message should be at least 10 characters").max(3000),
    preferred_contact: z.enum(["email", "phone"]),
    phone: z.string().trim(),
  })
  .refine((v) => v.preferred_contact === "email" || /^\+?[0-9 -]{8,20}$/.test(v.phone), { path: ["phone"], message: "Enter a valid phone number, or choose email" })
  .transform((v) => ({ ...v, phone: v.preferred_contact === "phone" ? v.phone : null }));

export function zodErrors(err: z.ZodError): Record<string, string> {
  const out: Record<string, string> = {};
  for (const issue of err.issues) {
    const key = issue.path.join(".");
    if (!out[key]) out[key] = issue.message;
  }
  return out;
}
