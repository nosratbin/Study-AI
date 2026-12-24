import { describe, expect, it } from "vitest";
import { changePasswordSchema, contactSchema, EMAIL_ALIAS_MESSAGE, isMinor, loginSchema, onboardingSchema, registerSchema, resetPasswordSchema, teacherApplicationSchema, zodErrors } from "./validation";

describe("registerSchema", () => {
  const ok = { full_name: "  Ayesha   Rahman ", email: " Ayesha@Example.com ", password: "secret123", confirm: "secret123" };

  it("normalises name and email", () => {
    const r = registerSchema.parse(ok);
    expect(r.full_name).toBe("Ayesha Rahman");
    expect(r.email).toBe("ayesha@example.com");
  });

  it("enforces password rules like the backend", () => {
    for (const password of ["short1", "lettersonly", "12345678"]) {
      const r = registerSchema.safeParse({ ...ok, password, confirm: password });
      expect(r.success).toBe(false);
    }
    const long = "a1".repeat(40);
    expect(registerSchema.safeParse({ ...ok, password: long, confirm: long }).success).toBe(false);
  });

  it("requires matching confirmation", () => {
    const r = registerSchema.safeParse({ ...ok, confirm: "other123" });
    expect(r.success).toBe(false);
    if (!r.success) expect(zodErrors(r.error).confirm).toBe("Passwords don't match");
  });

  it("rejects plus aliases with the backend's message", () => {
    const r = registerSchema.safeParse({ ...ok, email: "ayesha+school@example.com" });
    expect(r.success).toBe(false);
    if (!r.success) expect(zodErrors(r.error).email).toBe(EMAIL_ALIAS_MESSAGE);
    expect(registerSchema.safeParse({ ...ok, email: "a.yesha@example.com" }).success).toBe(true);
  });
});

describe("changePasswordSchema", () => {
  const ok = { current_password: "old", new_password: "better456", confirm: "better456" };

  it("applies the password rules to the new password only", () => {
    expect(changePasswordSchema.safeParse(ok).success).toBe(true);
    expect(changePasswordSchema.safeParse({ ...ok, new_password: "lettersonly", confirm: "lettersonly" }).success).toBe(false);
  });

  it("requires the current password and a matching confirmation", () => {
    const r = changePasswordSchema.safeParse({ ...ok, current_password: "" });
    expect(!r.success && zodErrors(r.error).current_password).toBe("Enter your current password");
    const m = changePasswordSchema.safeParse({ ...ok, confirm: "better457" });
    expect(!m.success && zodErrors(m.error).confirm).toBe("Passwords don't match");
  });
});

describe("resetPasswordSchema", () => {
  it("applies the password rules and the confirmation", () => {
    expect(resetPasswordSchema.safeParse({ new_password: "better456", confirm: "better456" }).success).toBe(true);
    expect(resetPasswordSchema.safeParse({ new_password: "better456", confirm: "better457" }).success).toBe(false);
    expect(resetPasswordSchema.safeParse({ new_password: "12345678", confirm: "12345678" }).success).toBe(false);
  });
});

describe("loginSchema", () => {
  it("rejects bad email", () => {
    expect(loginSchema.safeParse({ email: "x", password: "p" }).success).toBe(false);
  });
});

describe("onboarding", () => {
  const year = 2026;
  const base = { education_level: "college", birth_year: "2000", preferred_language: "en", interests: [], guardian_consent: false };

  it("accepts an adult without guardian consent", () => {
    expect(onboardingSchema(year).safeParse(base).success).toBe(true);
  });

  it("requires guardian consent for minors", () => {
    const minor = { ...base, education_level: "school", birth_year: "2013" };
    const r = onboardingSchema(year).safeParse(minor);
    expect(r.success).toBe(false);
    if (!r.success) expect(zodErrors(r.error).guardian_consent).toBeDefined();
    expect(onboardingSchema(year).safeParse({ ...minor, guardian_consent: true }).success).toBe(true);
  });

  it("rejects too-young and missing level", () => {
    expect(onboardingSchema(year).safeParse({ ...base, birth_year: "2022" }).success).toBe(false);
    expect(onboardingSchema(year).safeParse({ ...base, education_level: "" }).success).toBe(false);
  });

  it("treats anyone who may still be 17 as a minor", () => {
    expect(isMinor(2008, 2026)).toBe(true);
    expect(isMinor(2007, 2026)).toBe(false);
  });
});

describe("contactSchema", () => {
  it("validates message length", () => {
    expect(contactSchema.safeParse({ name: "Rina", email: "r@example.com", subject: "Hi", message: "short" }).success).toBe(false);
  });
});

describe("teacherApplicationSchema", () => {
  const ok = {
    institution: "Padma College", position: "Lecturer", subjects: "Python, ICT, python,", work_email: " Rina@Padma.example.com ", proof_url: "", eiin: "",
    note: "", is_adult: true,
  };
  const errors = (change: object) => {
    const r = teacherApplicationSchema.safeParse({ ...ok, ...change });
    return r.success ? {} : zodErrors(r.error);
  };

  it("cleans subjects and the work email", () => {
    const r = teacherApplicationSchema.parse(ok);
    expect(r.subjects).toEqual(["Python", "ICT"]);
    expect(r.work_email).toBe("rina@padma.example.com");
  });

  it("needs one thing to check, and refuses what proves nothing", () => {
    expect(errors({ work_email: "" })).toHaveProperty("evidence");
    expect(Object.keys(errors({ work_email: "", institution: "" })).sort()).toEqual(["evidence", "institution"]);
    expect(errors({ work_email: "", eiin: "123456" })).toEqual({});
    expect(errors({ work_email: "", proof_url: "https://padma.example.com/staff" })).toEqual({});
    for (const email of ["rina@gmail.com", "rina@yahoo.co.uk", "nope", "rina+x@padma.example.com"]) expect(errors({ work_email: email })).toHaveProperty("work_email");
    expect(errors({ proof_url: "http://padma.example.com" })).toHaveProperty("proof_url", "Use a full https:// link");
    expect(errors({ eiin: "12345" })).toHaveProperty("eiin", "An EIIN has 6 digits");
    expect(errors({ subjects: " , " })).toHaveProperty("subjects", "Add at least one subject");
    expect(errors({ is_adult: false })).toHaveProperty("is_adult");
  });
});
