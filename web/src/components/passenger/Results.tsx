"use client";

import { useEffect, useRef } from "react";
import { DirectionNote } from "@/components/shared/DirectionNote";
import { Reveal } from "@/components/shared/Reveal";
import { EmptyState } from "@/components/shared/Status";
import { Button } from "@/components/ui/button";
import { journeyLink, type SearchValues } from "@/lib/search";
import type { JourneySearch, Place } from "@/lib/types";
import { count, JOURNEY_TYPES } from "@/lib/words";
import { RouteCard } from "./RouteCard";

export type Side = "origin" | "destination";

interface Props {
  result: JourneySearch;
  values: SearchValues;
  onChoose: (side: Side, stop: string) => void;
}

const SIDES: Record<Side, string> = { origin: "From", destination: "To" };
const HEADINGS: Record<JourneySearch["status"], string> = {
  ok: "Available Routes",
  needs_input: "Please confirm your stops",
  same_stop: "Both stops are the same",
  no_route: "No route found",
};

export function Results({ result, values, onChoose }: Props) {
  const title = useRef<HTMLHeadingElement>(null);
  // Bring the answer into view and let screen readers start there.
  useEffect(() => title.current?.focus(), [result]);

  return (
    <section aria-labelledby="results" className="space-y-6">
      <div>
        <h1
          id="results"
          ref={title}
          tabIndex={-1}
          className="text-secondary scroll-mt-24 text-3xl font-extrabold outline-none"
        >
          {HEADINGS[result.status]}
        </h1>
        {result.status === "ok" && (
          <p className="text-muted-foreground mt-1">
            Journeys with the fewest bus changes. More changes are shown only when needed.
          </p>
        )}
      </div>
      {result.status === "needs_input" && (
        <>
          <Question side="origin" place={result.origin} onChoose={onChoose} />
          <Question side="destination" place={result.destination} onChoose={onChoose} />
        </>
      )}
      {result.status === "same_stop" && (
        <p>Both stops are {result.origin.stop_name}. Change one of them and search again.</p>
      )}
      {result.status === "no_route" && (
        <EmptyState title={`${result.origin.stop_name} to ${result.destination.stop_name}`}>
          <p>The dataset has no journey between these stops, even with two bus changes.</p>
        </EmptyState>
      )}
      {result.status !== "needs_input" && <Alternatives result={result} onChoose={onChoose} />}
      {(result.status === "ok" || result.status === "no_route") && (
        <DirectionNote policy={result.direction_policy} />
      )}
      {JOURNEY_TYPES.map(({ type, heading }) => {
        const journeys = result.journeys.filter((journey) => journey.journey_type === type);
        if (journeys.length === 0) return null;
        return (
          <section key={type} aria-label={heading} className="space-y-3">
            <div className="flex items-center justify-between gap-3">
              <h2 className="bg-primary text-primary-foreground rounded-lg px-5 py-2 text-lg font-bold">
                {heading}
              </h2>
              <p className="bg-accent text-accent-foreground rounded-full px-3 py-1 text-sm font-semibold">
                {count(journeys.length, "Result")}
              </p>
            </div>
            {journeys.map((journey, index) => (
              <Reveal key={journey.legs.map((leg) => leg.route_id).join("|")} order={index}>
                <RouteCard journey={journey} href={journeyLink(values, journey)} />
              </Reveal>
            ))}
          </section>
        );
      })}
    </section>
  );
}

function StopButtons({
  side,
  stops,
  onChoose,
}: { side: Side; stops: string[] } & Pick<Props, "onChoose">) {
  return (
    <ul className="flex flex-wrap gap-2">
      {stops.map((stop) => (
        <li key={stop}>
          <Button type="button" variant="outline" onClick={() => onChoose(side, stop)}>
            {stop}
          </Button>
        </li>
      ))}
    </ul>
  );
}

function Question({
  side,
  place,
  onChoose,
}: { side: Side; place: Place } & Pick<Props, "onChoose">) {
  // A settled stop is only repeated here, not asked about.
  const options = place.stop_name ? [] : place.candidates.map((c) => c.stop_name);
  return (
    <section aria-label={SIDES[side]} className="panel space-y-3 p-5">
      <h2 className="text-lg font-bold">{SIDES[side]}</h2>
      {place.stop_name && <p>{place.stop_name}</p>}
      {place.status === "missing" && (
        <p>This place was not clear. Use &ldquo;Edit search&rdquo; to write it again.</p>
      )}
      {place.status === "not_found" && (
        <p>
          No stop is called &ldquo;{place.phrase}&rdquo;. Try another spelling or a nearby stop.
        </p>
      )}
      {place.status === "suggested" && <p>Did you mean this by &ldquo;{place.phrase}&rdquo;?</p>}
      {place.status === "ambiguous" && (
        <p>Several stops are similar to &ldquo;{place.phrase}&rdquo;. Choose yours.</p>
      )}
      {options.length > 0 && <StopButtons side={side} stops={options} onChoose={onChoose} />}
    </section>
  );
}

function Alternatives({ result, onChoose }: Pick<Props, "result" | "onChoose">) {
  return (["origin", "destination"] as const)
    .filter((side) => result[side].alternatives.length > 0)
    .map((side) => (
      <div key={side} className="space-y-2">
        <p>
          The dataset also has a separate stop with a name like {result[side].stop_name}. Search
          with it instead:
        </p>
        <StopButtons side={side} stops={result[side].alternatives} onChoose={onChoose} />
      </div>
    ));
}
