// The parts of the API contract this website uses. The full contract is at /docs on the backend.

export type MatchStatus = "matched" | "suggested" | "ambiguous" | "not_found";

export interface Place {
  phrase: string | null;
  status: MatchStatus | "missing";
  stop_name: string | null;
  match_type: string | null;
  candidates: { stop_name: string; match_type: string }[];
  alternatives: string[];
}

export type Label = "Dataset-listed" | "Partially checked" | "Needs verification" | "Reviewed";

export interface Verification {
  label: Label;
  reasons: string[];
  direction_policy: string;
}

export interface Leg {
  route_id: string;
  category: string;
  board_stop: string;
  alight_stop: string;
  stops: { stop_name: string; stop_sequence: number }[];
  verification: Verification;
}

export type JourneyType = "direct" | "one_transfer" | "two_transfers";

export interface Journey {
  origin: string;
  destination: string;
  journey_type: JourneyType;
  transfer_count: number;
  transfer_stops: string[];
  stop_hops: number;
  legs: Leg[];
  verification: Verification;
}

export interface JourneySearch {
  status: "ok" | "needs_input" | "same_stop" | "no_route";
  origin: Place;
  destination: Place;
  journeys: Journey[];
  direction_policy: string;
}

export interface SourceRow {
  route_id: string;
  category: string;
  stop_sequence: number;
  stop_name: string;
  latitude: number | null;
  longitude: number | null;
  coord_status: string;
  source_line: number;
}

export interface StopDetails {
  stop_name: string;
  routes: SourceRow[];
}

export interface StopSummary {
  stop_name: string;
  categories: string[];
  route_count: number;
}

export interface DatasetInfo {
  source_file: string;
  dataset_version: string;
  validated_at: string;
  row_count: number;
  route_count: number;
  stop_count: number;
  category_counts: Record<string, number>;
  coord_status_counts: Record<string, number>;
  warnings: string[];
}

export interface RouteList {
  routes: { route_id: string; category: string }[];
}

export type ReportStatus = "pending" | "accepted" | "rejected" | "needs_more_information";

export interface Report {
  feedback_id: string;
  issue_type: string;
  route_id: string | null;
  stop_name: string | null;
  description: string;
  suggested_correction: string | null;
  status: ReportStatus;
  created_at: string;
}

export interface ReportPage {
  total: number;
  reports: Report[];
}

export interface ReportDetails extends Report {
  decisions: {
    status: ReportStatus;
    note: string;
    reviewer_id: string;
    created_at: string;
    correction: { original_value: string | null; corrected_value: string | null } | null;
  }[];
  source_rows: SourceRow[];
}
