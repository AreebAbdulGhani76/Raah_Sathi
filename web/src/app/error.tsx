"use client";

import { Button } from "@/components/ui/button";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <main id="content" className="mx-auto w-full max-w-xl space-y-5 px-4 py-20 text-center">
      <div role="alert" className="space-y-5">
        <h1 className="text-3xl font-extrabold">Something went wrong</h1>
        <Button type="button" onClick={reset}>
          Try again
        </Button>
      </div>
    </main>
  );
}
