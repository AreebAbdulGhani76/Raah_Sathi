"""Evidence about a journey that does not come from the dataset itself."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from raah_sathi.models import IssueType, ReportStatus
from raah_sathi.routing import Leg


@dataclass(frozen=True)
class ReportEvidence:
    """The parts of a rider report that matter for a label."""

    issue_type: IssueType
    status: ReportStatus
    route_id: str | None = None
    stop_name: str | None = None

    def concerns(self, leg: Leg) -> bool:
        if self.route_id is None and self.stop_name is None:
            return False
        return self.route_id in (None, leg.route_id) and (
            self.stop_name is None or any(s.stop_name == self.stop_name for s in leg.stops)
        )


class FeedbackState(StrEnum):
    NONE = "none"
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    CONFLICTING = "conflicting"
    UNAVAILABLE = "unavailable"  # the reports could not be read


def feedback_state(reports: Iterable[ReportEvidence]) -> FeedbackState:
    """Sum up reports. Reviewer decisions that contradict each other come first."""
    decisions: dict[tuple, set[ReportStatus]] = {}
    for report in reports:
        subject = (report.issue_type, report.route_id, report.stop_name)
        decisions.setdefault(subject, set()).add(report.status)
    if any({ReportStatus.ACCEPTED, ReportStatus.REJECTED} <= found for found in decisions.values()):
        return FeedbackState.CONFLICTING
    found = set().union(*decisions.values())
    if ReportStatus.ACCEPTED in found:
        return FeedbackState.ACCEPTED
    if found & {ReportStatus.PENDING, ReportStatus.NEEDS_MORE_INFORMATION}:
        return FeedbackState.PENDING
    return FeedbackState.REJECTED if found else FeedbackState.NONE


class ReviewedDetail(StrEnum):
    STOPS = "stops_and_order"
    DIRECTION = "direction"
    OPERATION = "operating_now"


@dataclass(frozen=True)
class RouteReview:
    """An authorized reviewer's confirmation of some details of one route."""

    route_id: str
    confirmed: frozenset[ReviewedDetail]
    reviewer_id: str
    reviewed_at: date
    evidence: str

    def __post_init__(self) -> None:
        if not (self.confirmed and self.reviewer_id.strip() and self.evidence.strip()):
            raise ValueError("A review needs a reviewer, evidence and at least one detail")
