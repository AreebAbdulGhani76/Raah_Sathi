"use client";

import { ArrowLeft, ArrowRight, Info } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Bus as BusDrawing } from "@/components/brand/illustrations";
import { DirectionNote } from "@/components/shared/DirectionNote";
import { Reveal } from "@/components/shared/Reveal";
import { EmptyState, Failure, Loading } from "@/components/shared/Status";
import { VerificationBadge } from "@/components/shared/StatusBadge";
import { Button } from "@/components/ui/button";
import { useApi } from "@/lib/api";
import { findJourney, readSearch, searchLink, searchRequest } from "@/lib/search";
import type { Journey, JourneySearch } from "@/lib/types";
import { count, JOURNEY_TYPES } from "@/lib/words";
import { JourneyTimeline } from "./JourneyTimeline";

export function JourneyPage() {
  const params = useSearchParams();
  const values = readSearch(params);
  const { data, error, loading, reload } = useApi<JourneySearch>(searchRequest(values));
  const journey = data && findJourney(data.journeys, params);
  const back = searchLink(values);

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-8 sm:px-6">
      <Link href={back} className="text-link inline-flex min-h-11 items-center gap-2">
        <ArrowLeft aria-hidden="true" className="size-5" />
        Back
      </Link>
      {loading && <Loading>Loading the journey…</Loading>}
      {error && <Failure error={error} onRetry={reload} />}
      {!loading && !error && !journey && (
        <EmptyState title="This journey was not found">
          <p>Search again to see the journeys in the dataset.</p>
        </EmptyState>
      )}
      {journey && <Details journey={journey} />}
      <Button asChild size="lg" className="w-full">
        <Link href={back}>Back to Results</Link>
      </Button>
    </div>
  );
}

export function Details({ journey }: { journey: Journey }) {
  const type = JOURNEY_TYPES.find((known) => known.type === journey.journey_type);
  return (
    <Reveal className="space-y-6">
      <div className="panel overflow-hidden">
        <div className="relative bg-linear-to-r from-white to-[#cfe6ee] p-6 sm:pr-64">
          <p className="bg-success-soft text-success-ink inline-block rounded-md px-3 py-1 text-sm font-bold">
            {type?.badge}
          </p>
          <h1 className="text-secondary mt-3 flex flex-wrap items-center gap-x-3 text-3xl font-extrabold">
            {journey.origin}
            <ArrowRight aria-hidden="true" />
            <span className="sr-only">to</span>
            {journey.destination}
          </h1>
          <p className="mt-2 font-semibold">
            {journey.legs.map((leg) => `Route ${leg.route_id} (${leg.category})`).join(", then ")}
          </p>
          <p className="text-muted-foreground">{count(journey.stop_hops, "stop")} in total</p>
          <BusDrawing className="absolute right-4 bottom-2 hidden w-56 sm:block" />
        </div>
        <div className="border-t p-6">
          <JourneyTimeline journey={journey} />
        </div>
      </div>
      <section aria-labelledby="about" className="panel bg-accent/60 space-y-3 p-6">
        <div className="flex flex-wrap items-center gap-3">
          <Info aria-hidden="true" className="text-primary" />
          <h2 id="about" className="text-lg font-bold">
            About This Route
          </h2>
          <VerificationBadge label={journey.verification.label} />
        </div>
        <ul className="list-disc space-y-1.5 pl-5">
          {journey.verification.reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      </section>
      <DirectionNote policy={journey.verification.direction_policy} />
    </Reveal>
  );
}
