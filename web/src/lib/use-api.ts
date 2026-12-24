"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "@/lib/api";

/**
 * GET `path` on mount, when it changes, and when Next shows a kept page again. `path = null` skips the request.
 * If that last refresh can't reach the server, the page keeps what it already shows.
 */
export function useApi<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [nonce, setNonce] = useState(0);
  const loaded = useRef(""); // the last request that worked

  useEffect(() => {
    if (!path) return;
    let live = true;
    const request = `${nonce} ${path}`;
    api<T>(path).then(
      (d) => {
        if (!live) return;
        setData(d);
        setError(null);
        loaded.current = request;
      },
      (e) => {
        if (!live) return;
        if (loaded.current === request && (!(e instanceof ApiError) || e.status === 0 || e.status >= 500)) return;
        setError(e instanceof ApiError ? e : new ApiError(0, "unknown", "Something went wrong. Please try again."));
      },
    );
    return () => {
      live = false;
    };
  }, [path, nonce]);

  const reload = useCallback(() => {
    setError(null);
    setNonce((n) => n + 1);
  }, []);

  return { data, error, reload, setData };
}
