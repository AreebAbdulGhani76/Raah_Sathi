// Words shown for the values the API returns.

import type { ApiError } from "./api";
import type { JourneyType, ReportStatus } from "./types";

export const JOURNEY_TYPES: { type: JourneyType; heading: string; badge: string }[] = [
  { type: "direct", heading: "Direct Routes", badge: "Direct Route" },
  { type: "one_transfer", heading: "One Transfer", badge: "One Transfer" },
  { type: "two_transfers", heading: "Two Transfers", badge: "Two Transfers" },
];

export const ISSUE_TYPES: Record<string, string> = {
  incorrect_stop_name: "Stop name is wrong",
  incorrect_stop_location: "Stop location is wrong",
  stop_missing_from_route: "A stop is missing from a route",
  incorrect_stop_order: "Stops are in the wrong order",
  route_outdated: "This bus no longer runs",
  other: "Something else",
};

export const REPORT_STATUSES: Record<ReportStatus, string> = {
  pending: "Pending",
  needs_more_information: "Information requested",
  accepted: "Approved",
  rejected: "Rejected",
};

export const COORD_STATUSES: Record<string, string> = {
  geocoded_unverified: "Geocoded (Unverified)",
  estimated: "Estimated (Unverified)",
  missing: "Not in the dataset",
};

const KNOWN_ERRORS: Record<string, string> = {
  "A chosen stop is not in the dataset":
    "This stop is not in the dataset. Choose one from the list.",
  "This stop is not in the dataset": "This stop is not in the dataset. Choose one from the list.",
  "This route is not in the dataset": "This route is not in the dataset.",
  "Name the route or the stop this report is about": "Choose a route or a stop.",
  "Name the stop this report is about": "Choose a stop. This kind of issue needs one.",
  "Name the route this report is about": "Choose a route. This kind of issue needs one.",
  "The dataset already lists this stop on this route":
    "This stop is already on this route. Leave the stop empty and name the missing one in the description.",
  "The dataset does not list this stop on this route": "This stop is not on this route.",
  "The email or password is not correct": "The email or password is not correct.",
  "This account may not review reports": "This account is not allowed to review reports.",
  "This report already has a final decision": "This report already has a final decision.",
  "There is no such report": "This report was not found.",
};

export function errorText(error: ApiError): string {
  if (error.detail && KNOWN_ERRORS[error.detail]) return KNOWN_ERRORS[error.detail]!;
  if (error.status === 429) return "Too many attempts. Please try again in a few minutes.";
  if (error.status === 413 || error.status === 422)
    return "Some details are not valid. Please check them and send again.";
  return "The server did not answer. Please try again in a moment.";
}

export function formatDate(value: string): string {
  return new Date(value).toLocaleDateString("en-GB", { dateStyle: "medium" });
}

export function formatTime(value: string): string {
  return new Date(value).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" });
}

export function count(number: number, noun: string): string {
  return `${number.toLocaleString("en-GB")} ${noun}${number === 1 ? "" : "s"}`;
}
