"use client";

import { ChevronRight, MapPin } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { EmptyState, Failure, Loading } from "@/components/shared/Status";
import { FormField } from "@/components/shared/FormField";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { useApi, withQuery } from "@/lib/api";
import type { StopSummary } from "@/lib/types";
import { count } from "@/lib/words";

const PAGE_SIZE = 48;

export function StopsPage() {
  const { data, error, loading, reload } = useApi<{ stops: StopSummary[] }>({ path: "/api/stops" });
  const [text, setText] = useState("");
  const [category, setCategory] = useState("");
  const [shown, setShown] = useState(PAGE_SIZE);
  const stops = data?.stops ?? [];
  const categories = [...new Set(stops.flatMap((stop) => stop.categories))].sort();
  const found = stops.filter(
    (stop) =>
      stop.stop_name.toLowerCase().includes(text.trim().toLowerCase()) &&
      (!category || stop.categories.includes(category)),
  );

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div>
        <h1 className="text-secondary text-3xl font-extrabold sm:text-4xl">Explore Stops</h1>
        <p className="text-muted-foreground mt-1">Every stop name in the dataset.</p>
      </div>
      <div className="panel grid gap-4 p-5 sm:grid-cols-[2fr_1fr]">
        <FormField id="stop-filter" label="Stop name">
          <Input
            id="stop-filter"
            type="search"
            placeholder="e.g. Tower"
            value={text}
            onChange={(event) => {
              setText(event.target.value);
              setShown(PAGE_SIZE);
            }}
          />
        </FormField>
        <FormField id="category-filter" label="Bus category">
          <NativeSelect
            id="category-filter"
            value={category}
            onChange={(event) => {
              setCategory(event.target.value);
              setShown(PAGE_SIZE);
            }}
          >
            <NativeSelectOption value="">All</NativeSelectOption>
            {categories.map((name) => (
              <NativeSelectOption key={name}>{name}</NativeSelectOption>
            ))}
          </NativeSelect>
        </FormField>
      </div>
      {loading && <Loading>Loading stops…</Loading>}
      {error && <Failure error={error} onRetry={reload} />}
      {data && (
        <>
          <p role="status">{count(found.length, "stop")}</p>
          {found.length === 0 && <EmptyState title="No stop matches" />}
          <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {found.slice(0, shown).map((stop) => (
              <li key={stop.stop_name}>
                <StopCard stop={stop} />
              </li>
            ))}
          </ul>
          {found.length > shown && (
            <Button type="button" variant="outline" onClick={() => setShown(shown + PAGE_SIZE)}>
              Show more
            </Button>
          )}
        </>
      )}
    </div>
  );
}

function StopCard({ stop }: { stop: StopSummary }) {
  return (
    <Link
      href={withQuery("/stops/details", { name: stop.stop_name })}
      className="panel hover:border-primary/60 flex h-full items-center gap-3 p-4 transition-colors"
    >
      <MapPin aria-hidden="true" className="fill-primary text-card size-8 shrink-0" />
      <span className="min-w-0 flex-1">
        <span className="block font-bold break-words">{stop.stop_name}</span>
        <span className="text-muted-foreground block text-sm">
          {count(stop.route_count, "route")} · {stop.categories.join(", ")}
        </span>
      </span>
      <ChevronRight aria-hidden="true" className="text-primary size-5 shrink-0" />
    </Link>
  );
}
