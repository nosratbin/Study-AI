"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { api, ApiError, SESSION_EXPIRED_EVENT } from "./api";
import { getGoogleIdToken } from "./firebase";
import type { EducationLevel, Role, User } from "./types";
import { rememberPending, type PendingVerification } from "./verification";

interface AuthState {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  /** Creates the account and emails a code and link; there is no session until the email is verified. */
  register: (full_name: string, email: string, password: string) => Promise<PendingVerification>;
  verifyEmail: (email: string, code: string) => Promise<User>;
  verifyEmailLink: (token: string) => Promise<User>;
  /** Sets a new password with the token from the emailed link, and signs in. */
  resetPassword: (token: string, new_password: string) => Promise<User>;
  loginWithGoogle: () => Promise<User>;
  /** One-click guest visit. Students get a throwaway account; teacher and admin guests are shared and read-only. */
  loginAsGuest: (role: Role, level?: EducationLevel) => Promise<User>;
  /** Ends the session and loads `to` from scratch, so no page of this account stays in the tab. */
  logout: (to?: string) => Promise<void>;
  reload: () => Promise<void>;
}

const AuthContext = createContext<AuthState | null>(null);

/**
 * The signed-in user, or null when signed out. /auth/me refreshes the session itself on a 401.
 * Other failures (offline, 5xx) throw, so callers can keep the user they already have.
 */
async function fetchCurrentUser(): Promise<User | null> {
  try {
    return await api<User>("/auth/me");
  } catch (e) {
    if (e instanceof ApiError && e.status === 401) return null;
    throw e;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const lastId = useRef<string | null>(null);

  // Next keeps recent pages alive with their state. When someone else signs in to a tab whose session ran out, load
  // everything again so they don't get the last person's pages. The promise never settles: the page is going away.
  const signIn = useCallback((u: User): User | Promise<never> => {
    if (lastId.current && lastId.current !== u.id) {
      window.location.replace(homeFor(u));
      return new Promise<never>(() => {});
    }
    lastId.current = u.id;
    setUser(u);
    return u;
  }, []);

  // A temporary failure (offline, server restart) keeps the current user instead of signing them out.
  const reload = useCallback(async () => {
    try {
      const u = await fetchCurrentUser();
      if (u) await signIn(u);
      else setUser(null);
    } catch {
      /* keep previous state */
    }
  }, [signIn]);

  useEffect(() => {
    let active = true;
    const load = (attempt: number) =>
      fetchCurrentUser().then(
        (u) => {
          if (!active) return;
          if (u) signIn(u);
          setLoading(false);
        },
        () => {
          if (!active) return;
          if (attempt < 2) setTimeout(() => load(attempt + 1), 1500);
          else setLoading(false); // still unreachable: treat as signed out
        },
      );
    load(0);
    const onExpired = () => setUser(null);
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    return () => {
      active = false;
      window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
    };
  }, [signIn]);

  const value = useMemo<AuthState>(
    () => ({
      user,
      loading,
      reload,
      async login(email, password) {
        const r = await api<{ user: User }>("/auth/login", { method: "POST", body: { email, password } });
        return signIn(r.user);
      },
      async register(full_name, email, password) {
        const r = await api<{ email: string; resend_after: number }>("/auth/register", { method: "POST", body: { full_name, email, password } });
        return rememberPending(r.email, r.resend_after);
      },
      async verifyEmail(email, code) {
        const r = await api<{ user: User }>("/auth/verify-email", { method: "POST", body: { email, code } });
        return signIn(r.user);
      },
      async verifyEmailLink(token) {
        const r = await api<{ user: User }>("/auth/verify-email/link", { method: "POST", body: { token } });
        return signIn(r.user);
      },
      async resetPassword(token, new_password) {
        const r = await api<{ user: User }>("/auth/password/reset", { method: "POST", body: { token, new_password } });
        return signIn(r.user);
      },
      async loginWithGoogle() {
        const id_token = await getGoogleIdToken();
        const r = await api<{ user: User }>("/auth/google", { method: "POST", body: { id_token } });
        return signIn(r.user);
      },
      async loginAsGuest(role, level) {
        const r = await api<{ user: User }>("/auth/guest", { method: "POST", body: { role, ...(level ? { level } : {}) } });
        return signIn(r.user);
      },
      async logout(to = "/login") {
        await api("/auth/logout", { method: "POST" }).catch(() => undefined);
        window.location.replace(to);
      },
    }),
    [user, loading, reload, signIn],
  );

  return <AuthContext value={value}>{children}</AuthContext>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}

/** Where a user should land after signing in. */
export function homeFor(user: User): string {
  if (user.role === "student" && !user.onboarding_completed) return "/onboarding";
  return "/dashboard";
}
