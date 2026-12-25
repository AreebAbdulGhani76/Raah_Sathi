"""Types shared by all modules."""

from dataclasses import dataclass
from enum import StrEnum


@dataclass(frozen=True)
class SourceRow:
    """One row of the source CSV, with its values exactly as written.

    Coordinates are unverified and must not be used for routing or merging stops.
    """

    source_line: int  # line in the CSV file; the header is line 1
    route_id: str
    category: str
    stop_sequence: int
    stop_name: str
    latitude: float | None
    longitude: float | None
    coord_status: str


class IssueType(StrEnum):
    """What a rider can report."""

    STOP_NAME = "incorrect_stop_name"
    STOP_LOCATION = "incorrect_stop_location"
    STOP_MISSING = "stop_missing_from_route"
    STOP_ORDER = "incorrect_stop_order"
    ROUTE_OUTDATED = "route_outdated"
    OTHER = "other"


class ReportStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    NEEDS_MORE_INFORMATION = "needs_more_information"
