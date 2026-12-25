"use client";

import { ArrowLeft, Bus, CircleAlert, Flag, MapPin, Search, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { SkylineStrip } from "@/components/brand/illustrations";
import { Reveal } from "@/components/shared/Reveal";
import { Failure, Loading } from "@/components/shared/Status";
import { Button } from "@/components/ui/button";
import { useApi, withQuery } from "@/lib/api";
import { searchLink } from "@/lib/search";
import type { StopDetails } from "@/lib/types";
import { COORD_STATUSES, count } from "@/lib/words";

export function StopPage() {
  const name = useSearchParams().get("name") ?? "";
  const { data, error, loading, reload } = useApi<StopDetails>({
    path: `/api/stops/details?${new URLSearchParams({ name })}`,
  });
  return (
    <>
      <div className="mx-auto max-w-4xl space-y-6 px-4 py-8 sm:px-6">
        <Link href="/stops" className="text-link inline-flex min-h-11 items-center gap-2">
          <ArrowLeft aria-hidden="true" className="size-5" />
          All stops
        </Link>
        {loading && <Loading>Loading the stop…</Loading>}
        {error && <Failure error={error} onRetry={error.status === 404 ? undefined : reload} />}
        {data && <Stop stop={data} />}
      </div>
      <SkylineStrip className="h-32 w-full sm:h-44" />
    </>
  );
}

function Stop({ stop }: { stop: StopDetails }) {
  const unique = (values: string[]) => [...new Set(values)];
  const routes = unique(stop.routes.map((row) => row.route_id));
  const categories = unique(stop.routes.map((row) => row.category));
  const statuses = unique(stop.routes.map((row) => row.coord_status));
  return (
    <Reveal className="space-y-6">
      <div className="panel overflow-hidden">
        <div className="bg-muted flex items-center gap-4 p-6">
          <MapPin aria-hidden="true" className="fill-primary text-muted size-12 shrink-0" />
          <div className="min-w-0">
            <h1 className="text-secondary text-3xl font-extrabold break-words">{stop.stop_name}</h1>
            <p>Available Routes: {routes.join(", ")}</p>
          </div>
        </div>
        <dl className="divide-y px-6">
          <Fact icon={Bus} name="Bus Categories" value={categories.join(", ")} />
          <Fact
            icon={CircleAlert}
            name="Coordinate Status"
            value={statuses.map((status) => COORD_STATUSES[status] ?? status).join("; ")}
          />
        </dl>
      </div>
      <section aria-labelledby="about" className="panel space-y-4 p-6">
        <h2 id="about" className="text-xl font-bold">
          About This Stop
        </h2>
        <p>
          The dataset lists this stop on {count(routes.length, "route")}. Its map position has not
          been checked on the ground.
        </p>
        <ul className="grid gap-3 sm:grid-cols-2">
          {stop.routes.map((row) => (
            <li key={row.source_line} className="bg-background rounded-lg p-4">
              <p className="font-bold">Route {row.route_id}</p>
              <p className="text-muted-foreground text-sm">
                {row.category} · stop number {row.stop_sequence}
              </p>
            </li>
          ))}
        </ul>
      </section>
      <div className="grid gap-3 sm:grid-cols-2">
        <Button asChild size="lg">
          <Link href={searchLink({ originStop: stop.stop_name })}>
            <Search aria-hidden="true" />
            Find routes from here
          </Link>
        </Button>
        <Button asChild size="lg" variant="outline">
          <Link href={withQuery("/report", { stop: stop.stop_name })}>
            <Flag aria-hidden="true" />
            Report an Issue
          </Link>
        </Button>
      </div>
    </Reveal>
  );
}

function Fact({ icon: Icon, name, value }: { icon: LucideIcon; name: string; value: string }) {
  return (
    <div className="flex items-center gap-4 py-5">
      <span className="bg-accent text-primary grid size-12 shrink-0 place-items-center rounded-full">
        <Icon aria-hidden="true" />
      </span>
      <div>
        <dt className="font-bold">{name}</dt>
        <dd>{value}</dd>
      </div>
    </div>
  );
}
