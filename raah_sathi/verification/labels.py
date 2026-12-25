"""Decide how far a journey can be trusted, and say why.

Being listed in the dataset is not proof that a bus runs. A geocoded position is not a
verified one. A report nobody has reviewed is not proof either way.
"""

from collections import Counter
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType

from raah_sathi.models import ReportStatus, SourceRow
from raah_sathi.routing import DirectionPolicy, Journey, Leg, RouteNetwork
from raah_sathi.verification.evidence import (
    FeedbackState,
    ReportEvidence,
    ReviewedDetail,
    RouteReview,
    feedback_state,
)


class UnsupportedLegError(ValueError):
    """A leg is not in the route network, so it must not be shown at all."""


class VerificationLabel(StrEnum):
    DATASET_LISTED = "Dataset-listed"
    PARTIALLY_CHECKED = "Partially checked"
    NEEDS_VERIFICATION = "Needs verification"
    REVIEWED = "Reviewed"


@dataclass(frozen=True)
class Verification:
    label: VerificationLabel
    reasons: tuple[str, ...]  # never empty
    coordinate_statuses: Mapping[str, int]  # number of stops with each source status
    feedback: FeedbackState
    direction_policy: DirectionPolicy


@dataclass(frozen=True)
class JourneyVerification:
    journey: Verification
    legs: tuple[Verification, ...]  # in the order of the journey's legs


# A new policy must get its own wording here before it can be used.
DIRECTION_REASONS = {
    DirectionPolicy.LISTED_ORDER: (
        "The direction follows the order of stops in the dataset. "
        "It has not been confirmed on the ground."
    ),
}


def verify_journey(
    journey: Journey,
    network: RouteNetwork,
    reports: Collection[ReportEvidence] | None = (),
    reviews: Collection[RouteReview] = (),
) -> JourneyVerification:
    """Label a journey and its legs. Pass reports=None if the reports could not be read."""
    for leg in journey.legs:
        _check_listed(leg, network)
    return JourneyVerification(
        _verify(journey.legs, network.direction_policy, reports, reviews),
        tuple(_verify((leg,), network.direction_policy, reports, reviews) for leg in journey.legs),
    )


def _check_listed(leg: Leg, network: RouteNetwork) -> None:
    route = network.routes.get(leg.route_id)
    if route and len(leg.stops) > 1:
        start = leg.stops[0].stop_sequence - 1
        if route.stops[start : start + len(leg.stops)] == leg.stops:
            return
    raise UnsupportedLegError(f"Route {leg.route_id} does not list this run of stops")


def _verify(
    legs: tuple[Leg, ...],
    policy: DirectionPolicy,
    reports: Collection[ReportEvidence] | None,
    reviews: Collection[RouteReview],
) -> Verification:
    # A transfer stop is on two legs but is one stop.
    stops = list({stop.stop_name: stop for leg in legs for stop in leg.stops}.values())
    relevant = [r for r in reports or () if any(r.concerns(leg) for leg in legs)]
    feedback = FeedbackState.UNAVAILABLE if reports is None else feedback_state(relevant)
    # Only what is confirmed for every leg counts as confirmed for the whole.
    per_leg = [_confirmed(leg, reviews) for leg in legs]
    confirmed = frozenset.intersection(*per_leg)

    problems = _problems(stops, feedback)
    if problems:
        label = VerificationLabel.NEEDS_VERIFICATION
    elif confirmed == frozenset(ReviewedDetail) and len(legs) == 1:
        label = VerificationLabel.REVIEWED
    elif any(per_leg):
        # This includes reviewed legs joined by a transfer that nobody has checked.
        label = VerificationLabel.PARTIALLY_CHECKED
    else:
        label = VerificationLabel.DATASET_LISTED

    reasons = [
        *problems,
        *_dataset_reasons(legs, confirmed),
        *_review_reasons(legs, reviews),
        *([] if ReviewedDetail.DIRECTION in confirmed else [DIRECTION_REASONS[policy]]),
        *_transfer_reasons(legs),
        *_coordinate_reasons(stops),
        *_feedback_reasons(relevant, feedback),
    ]
    return Verification(
        label,
        tuple(reasons),
        MappingProxyType(dict(sorted(Counter(stop.coord_status for stop in stops).items()))),
        feedback,
        policy,
    )


def _confirmed(leg: Leg, reviews: Collection[RouteReview]) -> frozenset[ReviewedDetail]:
    return frozenset().union(*(r.confirmed for r in reviews if r.route_id == leg.route_id))


def _problems(stops: list[SourceRow], feedback: FeedbackState) -> list[str]:
    problems = []
    missing = [stop.stop_name for stop in stops if stop.coord_status == "missing"]
    if missing:
        problems.append(f"The dataset has no map position for: {', '.join(missing)}.")
    if feedback is FeedbackState.ACCEPTED:
        problems.append("A reviewer accepted a report that something here is wrong.")
    if feedback is FeedbackState.CONFLICTING:
        problems.append("Reviewed reports about this disagree with each other.")
    return problems


def _dataset_reasons(legs: tuple[Leg, ...], confirmed: frozenset[ReviewedDetail]) -> list[str]:
    routes = ", ".join(leg.route_id for leg in legs)
    several = len(legs) > 1
    reasons = [f"Listed in dataset: {'routes' if several else 'route'} {routes}."]
    if ReviewedDetail.OPERATION not in confirmed:
        reasons.append(
            "Nobody has confirmed that "
            f"{'all these buses are' if several else 'this bus is'} running now."
        )
    return reasons


def _review_reasons(legs: tuple[Leg, ...], reviews: Collection[RouteReview]) -> list[str]:
    wording = {
        ReviewedDetail.STOPS: "its stops and their order",
        ReviewedDetail.DIRECTION: "its direction",
        ReviewedDetail.OPERATION: "that it was running",
    }
    reasons = []
    for leg in legs:
        for review in sorted(
            (r for r in reviews if r.route_id == leg.route_id), key=lambda r: r.reviewed_at
        ):
            details = ", ".join(
                text for detail, text in wording.items() if detail in review.confirmed
            )
            reasons.append(
                f"Route {leg.route_id}: a reviewer confirmed {details} on {review.reviewed_at}."
            )
    return reasons


def _transfer_reasons(legs: tuple[Leg, ...]) -> list[str]:
    return [
        f"Changing buses at {leg.alight_stop} is based on both routes listing that stop name. "
        "It has not been checked on the ground."
        for leg in legs[:-1]
    ]


def _coordinate_reasons(stops: list[SourceRow]) -> list[str]:
    wording = {
        "geocoded_unverified": "found by address lookup and not verified",
        "estimated": "estimated",
    }
    counts = Counter(stop.coord_status for stop in stops)
    found = [f"{counts[status]} {text}" for status, text in wording.items() if counts[status]]
    return [f"Map positions of stops: {', '.join(found)}."] if found else []


def _feedback_reasons(reports: list[ReportEvidence], feedback: FeedbackState) -> list[str]:
    if feedback is FeedbackState.UNAVAILABLE:
        return ["Rider reports could not be checked right now."]
    waiting = sum(
        r.status in (ReportStatus.PENDING, ReportStatus.NEEDS_MORE_INFORMATION) for r in reports
    )
    if not waiting:
        return []
    if waiting == 1:
        return ["1 rider report is waiting for a decision. It does not affect this label."]
    return [f"{waiting} rider reports are waiting for a decision. They do not affect this label."]
