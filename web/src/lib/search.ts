import { withQuery, type ApiRequest } from "./api";
import type { Journey } from "./types";

/** What the passenger asked. It lives in the address bar, so Back and sharing work. */
export interface SearchValues {
  query?: string;
  origin?: string;
  destination?: string;
  originStop?: string;
  destinationStop?: string;
}

const NAMES: [keyof SearchValues, string][] = [
  ["query", "q"],
  ["origin", "from"],
  ["destination", "to"],
  ["originStop", "fromStop"],
  ["destinationStop", "toStop"],
];

export function readSearch(params: URLSearchParams): SearchValues {
  return Object.fromEntries(
    NAMES.flatMap(([key, name]) => (params.get(name) ? [[key, params.get(name)]] : [])),
  );
}

export function searchLink(values: SearchValues, page = "/results"): string {
  return withQuery(page, Object.fromEntries(NAMES.map(([key, name]) => [name, values[key]])));
}

/** A journey is the search that finds it plus its buses, so the link works after a reload. */
export function journeyLink(values: SearchValues, journey: Journey): string {
  const buses = journey.legs.map((leg) => ["bus", leg.route_id]);
  return `${searchLink(values, "/journey")}&${new URLSearchParams(buses)}`;
}

export function findJourney(journeys: Journey[], params: URLSearchParams): Journey | undefined {
  const wanted = JSON.stringify(params.getAll("bus"));
  return journeys.find((j) => JSON.stringify(j.legs.map((leg) => leg.route_id)) === wanted);
}

export function searchRequest(values: SearchValues): ApiRequest | null {
  const complete =
    values.query ||
    ((values.origin || values.originStop) && (values.destination || values.destinationStop));
  if (!complete) return null;
  return {
    path: "/api/journeys/search",
    method: "POST",
    body: {
      ...(values.query
        ? { query: values.query }
        : { origin: values.origin, destination: values.destination }),
      origin_stop: values.originStop,
      destination_stop: values.destinationStop,
    },
  };
}
