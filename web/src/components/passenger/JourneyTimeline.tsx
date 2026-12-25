import { cn } from "cn";
import { ArrowLeftRight, Bus, Flag } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";
import { withQuery } from "@/lib/api";
import type { Journey, Leg } from "@/lib/types";
import { count } from "@/lib/words";

/** Board, ride, change, get off: every stop of the journey from top to bottom. */
export function JourneyTimeline({ journey }: { journey: Journey }) {
  return (
    <ol aria-label="Journey">
      {journey.legs.map((leg, index) => {
        const previous = journey.legs[index - 1];
        return (
          <li key={leg.route_id}>
            {previous ? (
              <Point change title="Change at" stop={leg.board_stop}>
                Get off Route {previous.route_id}, board Route {leg.route_id}
              </Point>
            ) : (
              <Point title="Board at" stop={leg.board_stop}>
                Starting stop
              </Point>
            )}
            <Ride leg={leg} />
          </li>
        );
      })}
      <li>
        <Point last title="Get off at" stop={journey.destination}>
          Destination stop
        </Point>
      </li>
    </ol>
  );
}

function Point({
  title,
  stop,
  change,
  last,
  children,
}: {
  title: string;
  stop: string;
  change?: boolean;
  last?: boolean;
  children: ReactNode;
}) {
  return (
    <div className={cn("relative pl-14", !last && "pb-3")}>
      {!last && (
        <span aria-hidden="true" className="bg-primary absolute top-4 bottom-0 left-4 w-1" />
      )}
      <span
        aria-hidden="true"
        className={cn(
          "absolute top-0 left-0 grid size-9 place-items-center rounded-full border-4",
          change ? "border-warning bg-warning-soft text-warning-ink" : "border-secondary bg-card",
        )}
      >
        {change ? (
          <ArrowLeftRight className="size-4" />
        ) : (
          <span className="bg-primary size-2.5 rounded-full" />
        )}
      </span>
      <p className="text-lg font-bold">
        {title}{" "}
        <Link href={withQuery("/stops/details", { name: stop })} className="text-link">
          {stop}
        </Link>
      </p>
      <p className="text-muted-foreground">{children}</p>
    </div>
  );
}

function Ride({ leg }: { leg: Leg }) {
  const between = leg.stops.slice(1, -1);
  return (
    <div className="border-primary ml-4 border-l-4 pb-6 pl-9">
      <div className="bg-background space-y-2 rounded-lg p-4">
        <p className="flex items-center gap-2 font-bold">
          <Bus aria-hidden="true" className="text-primary size-5" />
          Route {leg.route_id}
          <span className="text-muted-foreground font-normal">{leg.category}</span>
        </p>
        {between.length === 0 ? (
          <p className="text-sm">Get off at the next stop</p>
        ) : (
          <details>
            <summary className="text-link py-2 text-sm">
              {count(between.length, "stop")} in between
            </summary>
            <ol className="text-sm">
              {between.map((stop) => (
                <li key={stop.stop_sequence} className="py-0.5">
                  {stop.stop_name}
                </li>
              ))}
            </ol>
          </details>
        )}
        <Link
          href={withQuery("/report", { route: leg.route_id })}
          className="text-link inline-flex min-h-11 items-center gap-2 text-sm"
        >
          <Flag aria-hidden="true" className="size-4" />
          Report an issue with Route {leg.route_id}
        </Link>
      </div>
    </div>
  );
}
