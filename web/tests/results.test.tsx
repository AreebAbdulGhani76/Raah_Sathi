import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, test, vi } from "vitest";
import { Details } from "@/components/passenger/JourneyPage";
import { Results } from "@/components/passenger/Results";
import { findJourney, journeyLink } from "@/lib/search";
import type { Journey, JourneySearch, Label, Leg, Place } from "@/lib/types";

afterEach(cleanup);

function verification(label: Label = "Dataset-listed") {
  return { label, reasons: [`Reason for ${label}`], direction_policy: "listed_order" };
}

function leg(route_id: string, ...stops: string[]): Leg {
  return {
    route_id,
    category: "Mini Bus",
    board_stop: stops[0]!,
    alight_stop: stops.at(-1)!,
    stops: stops.map((stop_name, index) => ({ stop_name, stop_sequence: index + 1 })),
    verification: verification(),
  };
}

function journey(legs: Leg[], label?: Label): Journey {
  return {
    origin: legs[0]!.board_stop,
    destination: legs.at(-1)!.alight_stop,
    journey_type: (["direct", "one_transfer", "two_transfers"] as const)[legs.length - 1]!,
    transfer_count: legs.length - 1,
    transfer_stops: legs.slice(1).map((l) => l.board_stop),
    stop_hops: 4,
    legs,
    verification: verification(label),
  };
}

function place(changes: Partial<Place> = {}): Place {
  return {
    phrase: "a",
    status: "matched",
    stop_name: "A",
    match_type: "exact",
    candidates: [],
    alternatives: [],
    ...changes,
  };
}

function show(changes: Partial<JourneySearch>) {
  const onChoose = vi.fn();
  const result: JourneySearch = {
    status: "ok",
    origin: place(),
    destination: place({ stop_name: "D" }),
    journeys: [],
    direction_policy: "listed_order",
    ...changes,
  };
  render(<Results result={result} values={{ query: "a se d" }} onChoose={onChoose} />);
  return onChoose;
}

const open = (stop_name: string) => ({ stop_name, match_type: "fuzzy" });

test("groups come in the order direct, one transfer, two transfers", () => {
  // The API never mixes these today. The order must hold even if it does.
  show({
    journeys: [
      journey([leg("R1", "A", "P"), leg("R2", "P", "Q"), leg("R3", "Q", "D")]),
      journey([leg("R4", "A", "T"), leg("R5", "T", "D")]),
      journey([leg("R6", "A", "B", "D")]),
    ],
  });
  expect(screen.getAllByRole("heading", { level: 2 }).map((h) => h.textContent)).toEqual([
    "Direct Routes",
    "One Transfer",
    "Two Transfers",
  ]);
});

test("a card names the buses and the change, and links to its own journey", () => {
  const wanted = journey([leg("R 4/D", "A", "B", "T"), leg("R5", "T", "D")]);
  const other = journey([leg("R5", "A", "T"), leg("R 4/D", "T", "D")]);
  show({ journeys: [other, wanted] });
  const card = screen.getByRole("article", { name: "Route R 4/D, then R5" });
  expect(within(card).getByText("Change at T")).toBeInTheDocument();
  const href = within(card).getByRole("link", { name: "View Journey" }).getAttribute("href")!;
  expect(href).toBe(journeyLink({ query: "a se d" }, wanted));
  expect(findJourney([other, wanted], new URL(href, "http://x").searchParams)).toBe(wanted);
});

test("the timeline tells where to board, change and get off", () => {
  render(<Details journey={journey([leg("R4", "A", "B", "T"), leg("R5", "T", "D")])} />);
  const steps = within(screen.getByRole("list", { name: "Journey" }));
  expect(steps.getByText(/^Board at/)).toHaveTextContent("Board at A");
  expect(steps.getByText(/^Change at/)).toHaveTextContent("Change at T");
  expect(steps.getByText("Get off Route R4, board Route R5")).toBeInTheDocument();
  expect(steps.getByText(/^Get off at$/)).toHaveTextContent("Get off at D");
  expect(steps.getByText("1 stop in between")).toBeInTheDocument();
  expect(screen.getByText("Dataset-listed")).toBeInTheDocument();
  expect(screen.getByText("Reason for Dataset-listed")).toBeVisible();
  expect(screen.getByText(/This is not confirmed/)).toBeVisible();
});

test.each<Label>(["Dataset-listed", "Partially checked", "Needs verification", "Reviewed"])(
  "the label %s is written out with its reasons",
  (label) => {
    show({ journeys: [journey([leg("R", "A", "D")], label)] });
    expect(screen.getByText(label)).toBeInTheDocument();
    expect(screen.getByText("Why this status?")).toBeInTheDocument();
    expect(screen.getByText(`Reason for ${label}`)).toBeInTheDocument();
  },
);

test("the direction limit is visible with journeys and without", () => {
  show({ journeys: [journey([leg("R", "A", "D")])] });
  expect(screen.getByText(/This is not confirmed/)).toBeVisible();
  cleanup();
  show({ status: "no_route" });
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("No route found");
  expect(screen.getByText(/This is not confirmed/)).toBeVisible();
  expect(screen.queryByRole("article")).toBeNull();
});

test("an ambiguous stop is only settled by the passenger", async () => {
  const onChoose = show({
    status: "needs_input",
    origin: place({ candidates: [open("A")] }),
    destination: place({
      phrase: "dee",
      status: "ambiguous",
      stop_name: null,
      candidates: [open("D1"), open("D2")],
    }),
  });
  expect(onChoose).not.toHaveBeenCalled();
  expect(screen.queryByRole("button", { name: "A" })).toBeNull(); // already settled
  await userEvent.click(screen.getByRole("button", { name: "D2" }));
  expect(onChoose).toHaveBeenCalledWith("destination", "D2");
});

test.each([
  ["missing", /was not clear/],
  ["not_found", /No stop is called/],
  ["suggested", /Did you mean this/],
  ["ambiguous", /Several stops are similar/],
] as const)("the state %s has its own message", (status, message) => {
  show({ status: "needs_input", origin: place({ status, stop_name: null }) });
  expect(
    within(screen.getByRole("region", { name: "From" })).getByText(message),
  ).toBeInTheDocument();
});

test("a similar stop is offered but stays separate", async () => {
  const onChoose = show({ origin: place({ alternatives: ["Sadar"] }) });
  await userEvent.click(screen.getByRole("button", { name: "Sadar" }));
  expect(onChoose).toHaveBeenCalledWith("origin", "Sadar");
});

test("the same stop twice is explained", () => {
  show({ status: "same_stop" });
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Both stops are the same");
});
