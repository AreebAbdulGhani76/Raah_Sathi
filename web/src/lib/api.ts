"use client";

import { useEffect, useState } from "react";

export interface ApiRequest {
  path: string;
  method?: "GET" | "POST" | "PATCH";
  body?: unknown;
}

const TIMEOUT_MS = 20_000;

export class ApiError extends Error {
  /** `status` is 0 when no answer came back. */
  constructor(
    readonly status: number,
    readonly detail: string | null = null,
  ) {
    super(detail ?? `Request failed (${status})`);
  }
}

export async function callApi<T>(request: ApiRequest, signal?: AbortSignal): Promise<T> {
  const timeout = AbortSignal.timeout(TIMEOUT_MS);
  let response: Response;
  try {
    response = await fetch(request.path, {
      method: request.method ?? "GET",
      headers: request.body === undefined ? undefined : { "Content-Type": "application/json" },
      body: request.body === undefined ? undefined : JSON.stringify(request.body),
      signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
    });
  } catch {
    throw new ApiError(0);
  }
  if (response.status === 204) return undefined as T;
  const answer = await response.json().catch(() => null);
  if (!response.ok || answer === null) {
    const detail = answer?.detail;
    throw new ApiError(response.status, typeof detail === "string" ? detail : null);
  }
  return answer as T;
}

/** Load something whenever the request changes. Pass null to load nothing. */
export function useApi<T>(request: ApiRequest | null) {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<{ key: string; data?: T; error?: ApiError }>();
  const key = request && JSON.stringify([request, attempt]);

  useEffect(() => {
    if (!key) return;
    const [wanted] = JSON.parse(key) as [ApiRequest, number];
    const controller = new AbortController();
    callApi<T>(wanted, controller.signal).then(
      (data) => controller.signal.aborted || setResult({ key, data }),
      (error: ApiError) => controller.signal.aborted || setResult({ key, error }),
    );
    return () => controller.abort();
  }, [key]);

  // An answer to an earlier request is never shown for the current one.
  const current = result?.key === key ? result : undefined;
  return {
    data: current?.data,
    error: current?.error,
    loading: key !== null && !current,
    reload: () => setAttempt((n) => n + 1),
  };
}

export function withQuery(path: string, values: Record<string, string | undefined | null>) {
  const query = new URLSearchParams();
  for (const [name, value] of Object.entries(values)) if (value) query.set(name, value);
  return query.size ? `${path}?${query}` : path;
}
