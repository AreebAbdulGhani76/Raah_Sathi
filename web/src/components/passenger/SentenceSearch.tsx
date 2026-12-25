"use client";

import { Search } from "lucide-react";
import Link from "next/link";
import type { FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { EXAMPLES } from "@/lib/examples";
import { searchLink, type SearchValues } from "@/lib/search";

export function SentenceSearch({
  initial = "",
  onSearch,
}: {
  initial?: string;
  onSearch: (values: SearchValues) => void;
}) {
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSearch({ query: String(new FormData(event.currentTarget).get("sentence")).trim() });
  }

  return (
    <div className="space-y-3">
      <form onSubmit={submit} className="space-y-2">
        <label htmlFor="sentence" className="block font-bold">
          Try Searching Naturally
        </label>
        <div className="flex gap-2">
          <Input
            id="sentence"
            name="sentence"
            maxLength={300}
            required
            defaultValue={initial}
            placeholder="Roman Urdu or English"
          />
          <Button type="submit" size="icon" className="size-12">
            <Search aria-hidden="true" />
            <span className="sr-only">Search this sentence</span>
          </Button>
        </div>
      </form>
      <ul aria-label="Examples" className="flex flex-wrap gap-2">
        {EXAMPLES.map((example) => (
          <li key={example}>
            <Link
              href={searchLink({ query: example })}
              lang="ur-Latn"
              className="bg-card hover:border-primary hover:text-primary flex min-h-11 items-center rounded-full border px-4 text-sm font-semibold transition-colors"
            >
              {example}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
