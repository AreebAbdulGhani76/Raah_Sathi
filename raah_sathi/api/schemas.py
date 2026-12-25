"""Request and response shapes of the public API."""

import unicodedata
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, SecretStr, model_validator

from raah_sathi.matching import MatchStatus
from raah_sathi.models import IssueType, ReportStatus
from raah_sathi.query_understanding import Language
from raah_sathi.routing import MAX_TRANSFERS, DirectionPolicy, JourneyType
from raah_sathi.verification import FeedbackState, VerificationLabel


def _clean(value: str) -> str:
    """Drop control and invisible characters, which have no place in a short text."""
    kept = (c for c in value if c == "\n" or unicodedata.category(c) not in {"Cc", "Cf", "Cs"})
    value = "".join(kept).strip()
    if not value:
        raise ValueError("must not be blank")
    return value


SearchText = Annotated[str, Field(max_length=300)]
Name = Annotated[str, Field(min_length=1, max_length=100)]
LongText = Annotated[str, Field(max_length=1000), AfterValidator(_clean)]
ShortText = Annotated[str, Field(max_length=200), AfterValidator(_clean)]


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")


# Stops


class CandidateOut(BaseModel):
    stop_name: str
    match_type: str


class StopSearchOut(BaseModel):
    status: MatchStatus
    candidates: list[CandidateOut]
    alternatives: list[str]


class SuggestionsOut(BaseModel):
    stops: list[str]


class StopSummaryOut(BaseModel):
    stop_name: str
    categories: list[str]
    route_count: int


class StopsOut(BaseModel):
    stops: list[StopSummaryOut]


class RouteOut(BaseModel):
    route_id: str
    category: str


class RoutesOut(BaseModel):
    routes: list[RouteOut]


class SourceRowOut(BaseModel):
    route_id: str
    category: str
    stop_sequence: int
    stop_name: str
    latitude: float | None
    longitude: float | None
    coord_status: str
    source_line: int


class StopDetailsOut(BaseModel):
    stop_name: str
    routes: list[SourceRowOut]
    dataset_version: str


# Journeys


class JourneyRequest(Request):
    """Either one sentence in `query`, or `origin` and `destination` texts.

    `origin_stop` and `destination_stop` are exact stop names the passenger has chosen. They
    win over the text.
    """

    query: SearchText | None = None
    origin: SearchText | None = None
    destination: SearchText | None = None
    origin_stop: Name | None = None
    destination_stop: Name | None = None
    max_transfers: Annotated[int, Field(ge=0, le=MAX_TRANSFERS, strict=True)] = MAX_TRANSFERS

    @model_validator(mode="after")
    def _has_both_sides(self):
        if self.query is not None:
            if self.origin is not None or self.destination is not None:
                raise ValueError("send either query, or origin and destination")
        elif (self.origin is None and self.origin_stop is None) or (
            self.destination is None and self.destination_stop is None
        ):
            raise ValueError("send query, or both an origin and a destination")
        return self


class SearchStatus(StrEnum):
    OK = "ok"
    NEEDS_INPUT = "needs_input"  # see the status of origin and destination
    SAME_STOP = "same_stop"
    NO_ROUTE = "no_route"


class PlaceOut(BaseModel):
    """How one side of the search was understood."""

    phrase: str | None
    # "missing" means the text does not clearly name this place.
    status: MatchStatus | Literal["missing"]
    stop_name: str | None  # set only when settled
    match_type: str | None  # exact, alias, or selected by the passenger
    candidates: list[CandidateOut]
    alternatives: list[str]


class VerificationOut(BaseModel):
    label: VerificationLabel
    reasons: list[str]
    coordinate_statuses: dict[str, int]
    feedback: FeedbackState
    direction_policy: DirectionPolicy


class LegStopOut(BaseModel):
    stop_name: str
    stop_sequence: int
    coord_status: str
    source_line: int


class LegOut(BaseModel):
    route_id: str
    category: str
    board_stop: str
    alight_stop: str
    stops: list[LegStopOut]
    verification: VerificationOut


class JourneyOut(BaseModel):
    origin: str
    destination: str
    journey_type: JourneyType
    transfer_count: int
    transfer_stops: list[str]
    stop_hops: int
    legs: list[LegOut]
    verification: VerificationOut


class JourneySearchOut(BaseModel):
    status: SearchStatus
    language: Language
    origin: PlaceOut
    destination: PlaceOut
    journeys: list[JourneyOut]
    direction_policy: DirectionPolicy
    dataset_version: str


# Dataset and health


class DatasetOut(BaseModel):
    source_file: str
    dataset_version: str
    validated_at: datetime
    row_count: int
    route_count: int
    stop_count: int
    category_counts: dict[str, int]
    coord_status_counts: dict[str, int]
    warnings: list[str]
    direction_policy: DirectionPolicy


class HealthOut(BaseModel):
    status: Literal["ok"]
    database: Literal["ok", "unavailable"]


# Feedback


class FeedbackRequest(Request):
    issue_type: IssueType
    route_id: Name | None = None
    stop_name: Name | None = None
    description: LongText
    suggested_correction: ShortText | None = None


class FeedbackReceipt(BaseModel):
    feedback_id: UUID
    status: ReportStatus


class LoginRequest(Request):
    email: Annotated[str, Field(min_length=3, max_length=254)]
    password: Annotated[SecretStr, Field(min_length=1, max_length=200)]


class DecisionRequest(Request):
    status: Literal[
        ReportStatus.ACCEPTED, ReportStatus.REJECTED, ReportStatus.NEEDS_MORE_INFORMATION
    ]
    note: LongText
    corrected_value: ShortText | None = None

    @model_validator(mode="after")
    def _correction_only_when_accepted(self):
        if self.corrected_value is not None and self.status is not ReportStatus.ACCEPTED:
            raise ValueError("corrected_value is only for accepted reports")
        return self


class ReportOut(BaseModel):
    feedback_id: UUID
    issue_type: IssueType
    route_id: str | None
    stop_name: str | None
    description: str
    suggested_correction: str | None
    status: ReportStatus
    created_at: datetime
    dataset_version: str


class ReportPageOut(BaseModel):
    total: int
    reports: list[ReportOut]


class CorrectionOut(BaseModel):
    original_value: str | None
    corrected_value: str | None


class DecisionOut(BaseModel):
    status: ReportStatus
    note: str
    reviewer_id: UUID
    created_at: datetime
    correction: CorrectionOut | None


class ReportDetailsOut(ReportOut):
    decisions: list[DecisionOut]
    source_rows: list[SourceRowOut]  # the route, or every listing of the stop
