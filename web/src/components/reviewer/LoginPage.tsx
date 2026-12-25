"use client";

import { Eye, EyeOff, Lock, Mail } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Logo } from "@/components/brand/Logo";
import { KarachiScene } from "@/components/brand/illustrations";
import { FormField } from "@/components/shared/FormField";
import { Failure } from "@/components/shared/Status";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { callApi, type ApiError } from "@/lib/api";

/** The backend checks the password and sets a cookie that this page cannot read. */
export function LoginPage() {
  const router = useRouter();
  const next = useSearchParams().get("next");
  const [visible, setVisible] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<ApiError>();

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSending(true);
    setError(undefined);
    try {
      await callApi({
        path: "/api/reviewer/login",
        method: "POST",
        body: { email: form.get("email"), password: form.get("password") },
      });
      // Only pages of the dashboard, never an address someone put in a link.
      router.replace(next?.startsWith("/reviewer/") ? next : "/reviewer");
    } catch (failure) {
      setError(failure as ApiError);
      setSending(false);
    }
  }

  return (
    <main id="content" className="grid min-h-dvh flex-1 lg:grid-cols-2">
      <section
        aria-label="RaahSathi"
        className="relative flex min-h-64 flex-col items-center overflow-hidden bg-[#073b45] px-6 py-10 text-center text-white lg:pt-28"
      >
        <Logo
          className="text-3xl text-white lg:text-5xl"
          markClassName="size-12 text-white lg:size-16"
        />
        <p className="mt-4 text-lg lg:text-2xl">
          Smarter Routes.
          <br />A Connected Karachi.
        </p>
        <KarachiScene
          tone="night"
          className="absolute inset-x-0 bottom-0 hidden h-[60%] w-full lg:block"
        />
      </section>
      <section className="flex items-center justify-center px-4 py-10">
        {/* method="post" keeps the password out of the address bar if scripts have not loaded. */}
        <form
          method="post"
          onSubmit={submit}
          className="panel w-full max-w-md space-y-5 p-6 sm:p-10"
        >
          <div className="text-center">
            <h1 className="text-secondary text-3xl font-extrabold">Reviewer Login</h1>
            <p className="text-muted-foreground mt-1">Access the admin dashboard</p>
          </div>
          <FormField id="email" label="Email Address">
            <div className="relative">
              <Mail aria-hidden="true" className="absolute top-3.5 left-4 size-5" />
              <Input
                id="email"
                name="email"
                type="email"
                autoComplete="username"
                className="pl-12"
                required
              />
            </div>
          </FormField>
          <FormField id="password" label="Password">
            <div className="relative">
              <Lock aria-hidden="true" className="absolute top-3.5 left-4 size-5" />
              <Input
                id="password"
                name="password"
                type={visible ? "text" : "password"}
                autoComplete="current-password"
                className="px-12"
                required
              />
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className="absolute top-0.5 right-0.5"
                onClick={() => setVisible(!visible)}
              >
                {visible ? <EyeOff aria-hidden="true" /> : <Eye aria-hidden="true" />}
                <span className="sr-only">{visible ? "Hide characters" : "Show characters"}</span>
              </Button>
            </div>
          </FormField>
          {error && <Failure error={error} />}
          <Button type="submit" size="lg" className="w-full" disabled={sending}>
            {sending ? "Logging in…" : "Login"}
          </Button>
          <p className="text-center">
            <Link href="/" className="text-link inline-flex min-h-11 items-center">
              Back to Home
            </Link>
          </p>
        </form>
      </section>
    </main>
  );
}
