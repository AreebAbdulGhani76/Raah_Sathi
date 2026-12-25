import re
from dataclasses import replace
from datetime import date

import pytest

from raah_sathi.models import IssueType, ReportStatus
from raah_sathi.routing import DirectionPolicy, Journey, build_network, find_journeys
from raah_sathi.verification import (
    FeedbackState,
    ReportEvidence,
    ReviewedDetail,
    RouteReview,
    UnsupportedLegError,
    VerificationLabel,
    verify_journey,
)
from raah_sathi.verification.labels import DIRECTION_REASONS

LISTED, PARTIAL = VerificationLabel.DATASET_LISTED, VerificationLabel.PARTIALLY_CHECKED
NEEDS, REVIEWED = VerificationLabel.NEEDS_VERIFICATION, VerificationLabel.REVIEWED
PENDING, ACCEPTED = ReportStatus.PENDING, ReportStatus.ACCEPTED
REJECTED, MORE = ReportStatus.REJECTED, ReportStatus.NEEDS_MORE_INFORMATION
EVERYTHING = frozenset(ReviewedDetail)


@pytest.fixture
def located(network):
    """Like the network fixture, but every stop has an unverified position."""

    def build(missing=(), estimated=(), **routes):
        rows = []
        for route in network(**routes).routes.values():
            for stop in route.stops:
                if stop.stop_name not in missing:
                    status = "estimated" if stop.stop_name in estimated else "geocoded_unverified"
                    stop = replace(stop, latitude=1.0, longitude=2.0, coord_status=status)
                rows.append(stop)
        return build_network(rows)

    return build


def check(network, origin, destination, reports=(), reviews=()):
    (journey,) = find_journeys(network, origin, destination)
    return verify_journey(journey, network, reports, reviews)


def report(status, route_id=None, stop_name=None, issue=IssueType.STOP_ORDER):
    return ReportEvidence(issue, status, route_id, stop_name)


def review(route_id, confirmed=EVERYTHING):
    return RouteReview(route_id, frozenset(confirmed), "R1", date(2026, 1, 2), "Rode the bus")


def text(verification):
    return " ".join(verification.reasons)


# Dataset evidence


def test_csv_only_journey_is_dataset_listed(located):
    result = check(located(R="A B C"), "A", "C").journey
    assert result.label is LISTED == "Dataset-listed"
    assert "Listed in dataset: route R." in result.reasons
    assert "Nobody has confirmed that this bus is running now." in result.reasons


def test_direction_assumption_is_visible(located):
    result = check(located(R="A B"), "A", "B").journey
    assert result.direction_policy is DirectionPolicy.LISTED_ORDER
    assert "follows the order of stops in the dataset" in text(result)


def test_every_direction_policy_has_wording():
    assert set(DIRECTION_REASONS) == set(DirectionPolicy)


def test_transfer_is_explained_on_the_journey_but_not_on_a_leg(located):
    result = check(located(R1="A T", R2="T D"), "A", "D")
    assert "Changing buses at T is based on both routes listing that stop name" in text(
        result.journey
    )
    assert len(result.legs) == 2
    assert all("Changing buses" not in text(leg) for leg in result.legs)


def test_leg_that_is_not_in_the_network_is_refused(located):
    network = located(R="A B C D")
    (journey,) = find_journeys(network, "A", "D")
    leg = journey.legs[0]
    for changed in (
        replace(leg, route_id="Unknown"),
        replace(leg, stops=leg.stops[::-1]),
        replace(leg, stops=(leg.stops[0], leg.stops[2])),
        replace(leg, stops=leg.stops[:1]),
        replace(leg, stops=(leg.stops[0], replace(leg.stops[1], stop_name="Invented"))),
    ):
        with pytest.raises(UnsupportedLegError):
            verify_journey(Journey((changed,)), network)


# Coordinates


def test_coordinate_statuses_are_counted_once_per_stop(located):
    result = check(located(estimated=["T"], R1="A T", R2="T D"), "A", "D")
    assert result.journey.coordinate_statuses == {"estimated": 1, "geocoded_unverified": 2}
    assert result.journey.label is LISTED
    assert "2 found by address lookup and not verified, 1 estimated" in text(result.journey)


def test_missing_position_needs_verification_only_where_it_is_used(located):
    network = located(missing=["A"], R1="A T", R2="T D")
    result = check(network, "A", "D")
    assert result.journey.label is NEEDS
    assert "no map position for: A." in result.journey.reasons[0]
    assert [leg.label for leg in result.legs] == [NEEDS, LISTED]
    assert check(network, "T", "D").journey.label is LISTED


# Rider reports


@pytest.mark.parametrize(
    ("statuses", "state", "label"),
    [
        ([], FeedbackState.NONE, LISTED),
        ([PENDING], FeedbackState.PENDING, LISTED),
        ([PENDING] * 20, FeedbackState.PENDING, LISTED),
        ([MORE], FeedbackState.PENDING, LISTED),
        ([REJECTED], FeedbackState.REJECTED, LISTED),
        ([REJECTED, PENDING], FeedbackState.PENDING, LISTED),
        ([ACCEPTED], FeedbackState.ACCEPTED, NEEDS),
        ([ACCEPTED, PENDING], FeedbackState.ACCEPTED, NEEDS),
        ([ACCEPTED, REJECTED], FeedbackState.CONFLICTING, NEEDS),
    ],
)
def test_only_reviewer_decisions_change_the_label(located, statuses, state, label):
    reports = [report(status, "R") for status in statuses]
    result = check(located(R="A B"), "A", "B", reports).journey
    assert (result.feedback, result.label) == (state, label)


def test_pending_report_does_not_hide_a_review(located):
    result = check(located(R="A B"), "A", "B", [report(PENDING, "R")], [review("R")]).journey
    assert result.label is REVIEWED
    assert "1 rider report is waiting for a decision" in text(result)


def test_decisions_about_different_things_do_not_conflict(located):
    reports = [report(ACCEPTED, "R", "A"), report(REJECTED, "R", "B")]
    result = check(located(R="A B"), "A", "B", reports).journey
    assert result.feedback is FeedbackState.ACCEPTED


def test_reports_count_only_where_they_belong(located):
    network = located(R1="A T X", R2="T D", R3="Y Z")
    for elsewhere in (("R3", None), (None, "Z"), ("R1", "X"), ("R3", "T"), (None, None)):
        result = check(network, "A", "D", [report(ACCEPTED, *elsewhere)])
        assert result.journey.feedback is FeedbackState.NONE, elsewhere
    on_first_leg = check(network, "A", "D", [report(ACCEPTED, "R1")])
    assert [leg.label for leg in on_first_leg.legs] == [NEEDS, LISTED]
    at_transfer = check(network, "A", "D", [report(ACCEPTED, None, "T")])
    assert [leg.label for leg in at_transfer.legs] == [NEEDS, NEEDS]


def test_unreadable_reports_are_disclosed(located):
    result = check(located(R="A B"), "A", "B", None).journey
    assert (result.feedback, result.label) == (FeedbackState.UNAVAILABLE, LISTED)
    assert "Rider reports could not be checked right now." in result.reasons


# Reviews


def test_fully_reviewed_route_is_reviewed(located):
    result = check(located(R="A B"), "A", "B", reviews=[review("R")]).journey
    assert result.label is REVIEWED
    assert "a reviewer confirmed its stops and their order" in text(result)
    assert "2026-01-02" in text(result)
    assert "Nobody has confirmed" not in text(result)


def test_partly_reviewed_route_is_partially_checked(located):
    reviews = [review("R", [ReviewedDetail.STOPS])]
    result = check(located(R="A B"), "A", "B", reviews=reviews).journey
    assert result.label is PARTIAL
    assert "Nobody has confirmed that this bus is running now." in result.reasons


def test_separate_reviews_add_up(located):
    reviews = [review("R", [detail]) for detail in ReviewedDetail]
    assert check(located(R="A B"), "A", "B", reviews=reviews).journey.label is REVIEWED


def test_unchecked_transfer_keeps_a_journey_from_being_reviewed(located):
    network = located(R1="A T", R2="T D")
    one = check(network, "A", "D", reviews=[review("R1")])
    assert one.journey.label is PARTIAL
    assert [leg.label for leg in one.legs] == [REVIEWED, LISTED]
    both = check(network, "A", "D", reviews=[review("R1"), review("R2")])
    assert both.journey.label is PARTIAL
    assert [leg.label for leg in both.legs] == [REVIEWED, REVIEWED]


def test_review_of_another_route_does_not_count(located):
    assert check(located(R="A B"), "A", "B", reviews=[review("S")]).journey.label is LISTED


def test_problems_win_over_reviews(located):
    network = located(missing=["A"], R="A B")
    assert check(network, "A", "B", reviews=[review("R")]).journey.label is NEEDS


@pytest.mark.parametrize(
    "change", [{"reviewer_id": " "}, {"evidence": ""}, {"confirmed": frozenset()}]
)
def test_review_needs_a_reviewer_and_evidence(change):
    with pytest.raises(ValueError, match="needs a reviewer"):
        replace(review("R"), **change)


# Wording


def test_reviewer_details_are_not_shown_to_passengers(located):
    result = check(located(R="A B"), "A", "B", reviews=[review("R")]).journey
    assert "R1" not in text(result)
    assert "Rode the bus" not in text(result)


def test_real_journeys_are_explained_without_unsupported_claims(real):
    _, network = real
    names = sorted(network.route_ids_by_stop)
    forbidden = re.compile(
        r"%|confiden|probab|fare|rupee|minute|hour|fast|cheap|schedule|\bverified by\b", re.I
    )
    seen = set()
    for origin in names[::9]:
        for destination in names[::11]:
            if origin == destination:
                continue
            for journey in find_journeys(network, origin, destination, limit=2):
                result = verify_journey(journey, network)
                for part in (result.journey, *result.legs):
                    seen.add(part.label)
                    assert part.reasons and all(part.reasons)
                    # Stop and route names come from the dataset, so only our wording counts.
                    wording = [r for r in part.reasons if not r.startswith("Changing buses")]
                    assert not forbidden.search(" ".join(wording))
                    has_missing = "missing" in part.coordinate_statuses
                    assert (part.label is NEEDS) == has_missing
                    if part.coordinate_statuses.get("geocoded_unverified"):
                        assert "not verified" in text(part)
    assert seen <= {LISTED, NEEDS}


def test_real_missing_position_is_disclosed(real):
    _, network = real
    (journey,) = find_journeys(network, "Orangi Zahoor Chowk 11½", "Banaras", limit=1)
    result = verify_journey(journey, network).journey
    assert result.label is NEEDS
    assert "Orangi Zahoor Chowk 11½" in result.reasons[0]
