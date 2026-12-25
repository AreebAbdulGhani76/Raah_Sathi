"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { useApi, withQuery, type ApiRequest } from "@/lib/api";

/** Load something only reviewers may see. Without a login, go to the login page. */
export function useReviewerApi<T>(request: ApiRequest) {
  const router = useRouter();
  const path = usePathname();
  const result = useApi<T>(request);
  const loggedOut = result.error?.status === 401;

  useEffect(() => {
    if (loggedOut) router.replace(withQuery("/reviewer/login", { next: path }));
  }, [loggedOut, path, router]);

  return loggedOut ? { ...result, error: undefined, loading: true } : result;
}
