import { ArrowRight, Bus, ChevronRight } from "lucide-react";
import Link from "next/link";
import { Fragment } from "react";
import { VerificationBadge } from "@/components/shared/StatusBadge";
import { Button } from "@/components/ui/button";
import type { Journey } from "@/lib/types";
import { count } from "@/lib/words";

export function RouteCard({ journey, href }: { journey: Journey; href: string }) {
  const routes = journey.legs.map((leg) => leg.route_id);
  const categories = [...new Set(journey.legs.map((leg) => leg.category))];
  return (
    <article
      aria-label={`Route ${routes.join(", then ")}`}
      className="panel hover:border-primary/50 space-y-4 p-5 transition-colors"
    >
      <div className="flex flex-wrap items-center gap-4">
        <span className="bg-accent text-primary grid size-12 shrink-0 place-items-center rounded-full">
          <Bus aria-hidden="true" />
        </span>
        <div className="min-w-0 flex-1 basis-48">
          <h3 className="flex flex-wrap items-center gap-x-2 text-lg font-bold">
            {routes.map((route, index) => (
              <Fragment key={route}>
                {index > 0 && <ArrowRight aria-hidden="true" className="size-4" />}
                <span>Route {route}</span>
              </Fragment>
            ))}
          </h3>
          {journey.transfer_stops.length > 0 && (
            <p>Change at {journey.transfer_stops.join(", then ")}</p>
          )}
          <p className="text-muted-foreground text-sm">
            {categories.join(", ")} · {count(journey.stop_hops, "stop")}
          </p>
        </div>
        <Button asChild className="w-full sm:w-auto">
          <Link href={href}>
            View Journey
            <ChevronRight aria-hidden="true" />
          </Link>
        </Button>
      </div>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2 border-t pt-4 text-sm">
        <VerificationBadge label={journey.verification.label} />
        <details className="min-w-0 flex-1 basis-52">
          <summary className="text-link py-2">Why this status?</summary>
          <ul className="list-disc space-y-1.5 pl-5">
            {journey.verification.reasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        </details>
      </div>
    </article>
  );
}
