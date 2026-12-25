"use client";

import { ArrowLeftRight, MapPin, Pencil, Route } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { EmptyState, Failure, Loading } from "@/components/shared/Status";
import { Button } from "@/components/ui/button";
import { useApi } from "@/lib/api";
import { readSearch, searchLink, searchRequest, type SearchValues } from "@/lib/search";
import type { JourneySearch } from "@/lib/types";
import { Results, type Side } from "./Results";
import { SearchForm } from "./SearchForm";
import { SentenceSearch } from "./SentenceSearch";

export function ResultsPage() {
  const params = useSearchParams();
  // A new address means a new search, so everything starts again from it.
  return <Search key={params.toString()} values={readSearch(params)} />;
}

function Search({ values }: { values: SearchValues }) {
  const router = useRouter();
  const request = searchRequest(values);
  const { data, error, loading, reload } = useApi<JourneySearch>(request);
  const [editing, setEditing] = useState(!request);
  const from = data?.origin.stop_name ?? undefined;
  const to = data?.destination.stop_name ?? undefined;

  function search(next: SearchValues) {
    if (searchLink(next) === searchLink(values)) reload();
    else router.push(searchLink(next));
  }

  function choose(side: Side, stop: string) {
    // Naming both stops keeps an earlier choice, also when the search was one sentence.
    const settled = {
      originStop: values.originStop ?? from,
      destinationStop: values.destinationStop ?? to,
      [side === "origin" ? "originStop" : "destinationStop"]: stop,
    };
    const complete = settled.originStop && settled.destinationStop;
    search(complete ? settled : { ...values, ...settled });
  }

  return (
    <div className="mx-auto max-w-4xl space-y-8 px-4 py-8 sm:px-6">
      {request && (
        <section aria-label="Your search" className="panel flex flex-wrap items-center gap-4 p-4">
          <End
            name="From"
            stop={from ?? data?.origin.phrase ?? values.originStop ?? values.origin}
          />
          <Button
            type="button"
            variant="outline"
            size="icon"
            className="bg-accent rounded-full"
            disabled={!from || !to}
            onClick={() => search({ originStop: to, destinationStop: from })}
          >
            <ArrowLeftRight aria-hidden="true" />
            <span className="sr-only">Search the way back</span>
          </Button>
          <End
            name="To"
            stop={to ?? data?.destination.phrase ?? values.destinationStop ?? values.destination}
          />
          <Button
            type="button"
            variant="outline"
            aria-expanded={editing}
            className="w-full sm:w-auto"
            onClick={() => setEditing(!editing)}
          >
            <Pencil aria-hidden="true" />
            Edit search
          </Button>
        </section>
      )}
      {editing && (
        <section aria-label="Search" className="panel space-y-6 p-4 sm:p-6">
          <SearchForm
            initial={values.query ? { originStop: from, destinationStop: to } : values}
            onSearch={search}
          />
          <SentenceSearch initial={values.query} onSearch={search} />
        </section>
      )}
      {!request && (
        <EmptyState icon={Route} title="Where do you want to go?">
          <p>Choose both stops, or write one sentence. Routes will appear here.</p>
        </EmptyState>
      )}
      {loading && <Loading>Finding routes…</Loading>}
      {error && <Failure error={error} onRetry={reload} />}
      {data && <Results result={data} values={values} onChoose={choose} />}
    </div>
  );
}

function End({ name, stop }: { name: string; stop?: string }) {
  return (
    <div className="flex min-w-32 flex-1 items-center gap-3">
      <MapPin aria-hidden="true" className="fill-primary text-card size-7 shrink-0" />
      <div className="min-w-0">
        <p className="text-muted-foreground text-sm">{name}</p>
        <p className="font-bold break-words">{stop ?? "Not clear yet"}</p>
      </div>
    </div>
  );
}
