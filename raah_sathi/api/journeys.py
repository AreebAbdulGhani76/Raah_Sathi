"""Turn a journey request into stops, journeys and labels. All decisions are made elsewhere."""

import logging

from sqlalchemy.exc import SQLAlchemyError

from raah_sathi.api.schemas import (
    CandidateOut,
    JourneyOut,
    JourneyRequest,
    JourneySearchOut,
    LegOut,
    LegStopOut,
    PlaceOut,
    SearchStatus,
    VerificationOut,
)
from raah_sathi.api.services import Services
from raah_sathi.matching import MatchResult, MatchStatus
from raah_sathi.query_understanding import Language, parse_fields, parse_sentence
from raah_sathi.routing import Journey, UnknownStopError, find_journeys
from raah_sathi.verification import (
    JourneyVerification,
    ReportEvidence,
    Verification,
    verify_journey,
)

logger = logging.getLogger(__name__)


def search_journeys(request: JourneyRequest, services: Services) -> JourneySearchOut:
    if request.query is not None:
        parsed = parse_sentence(request.query)
    else:
        parsed = parse_fields(request.origin or "", request.destination or "")
    origin = _place(request.origin_stop, request.origin, parsed.origin_phrase, services)
    destination = _place(
        request.destination_stop, request.destination, parsed.destination_phrase, services
    )

    journeys: list[JourneyOut] = []
    if origin.stop_name is None or destination.stop_name is None:
        status = SearchStatus.NEEDS_INPUT
    elif origin.stop_name == destination.stop_name:
        status = SearchStatus.SAME_STOP
    else:
        found = find_journeys(
            services.network, origin.stop_name, destination.stop_name, request.max_transfers
        )
        reports = _reports(found, services)
        journeys = [_journey(j, verify_journey(j, services.network, reports)) for j in found]
        status = SearchStatus.OK if found else SearchStatus.NO_ROUTE
    return JourneySearchOut(
        status=status,
        language=parsed.language if request.query or request.origin else Language.UNKNOWN,
        origin=origin,
        destination=destination,
        journeys=journeys,
        direction_policy=services.network.direction_policy,
        dataset_version=services.dataset.report.sha256,
    )


def candidates_out(result: MatchResult) -> list[CandidateOut]:
    return [CandidateOut(stop_name=c.stop_name, match_type=c.match_type) for c in result.candidates]


def _place(
    chosen: str | None, field: str | None, phrase: str | None, services: Services
) -> PlaceOut:
    if chosen is not None:
        if services.catalogue.get(chosen) is None:
            raise UnknownStopError(chosen)
        return PlaceOut(
            phrase=phrase,
            status=MatchStatus.MATCHED,
            stop_name=chosen,
            match_type="selected",
            candidates=[],
            alternatives=[],
        )
    result = None
    if field is not None:
        # A field that already is a stop name must not lose words to the sentence rules.
        whole = services.matcher.match(field)
        if whole.status is MatchStatus.MATCHED:
            phrase, result = field.strip(), whole
    if result is None and phrase is not None:
        result = services.matcher.match(phrase)
    if result is None:
        return PlaceOut(
            phrase=None,
            status="missing",
            stop_name=None,
            match_type=None,
            candidates=[],
            alternatives=[],
        )
    return PlaceOut(
        phrase=phrase,
        status=result.status,
        stop_name=result.stop_name,
        match_type=result.candidates[0].match_type if result.stop_name else None,
        candidates=candidates_out(result),
        alternatives=list(result.alternatives),
    )


def _reports(
    journeys: tuple[Journey, ...], services: Services
) -> tuple[ReportEvidence, ...] | None:
    """Rider reports for these journeys, or None if they cannot be read right now."""
    if not journeys:
        return ()
    if services.store is None:
        return None
    legs = [leg for journey in journeys for leg in journey.legs]
    try:
        return services.store.evidence(
            {leg.route_id for leg in legs}, {stop.stop_name for leg in legs for stop in leg.stops}
        )
    except SQLAlchemyError as error:
        logger.warning("Rider reports are unavailable: %s", type(error).__name__)
        return None


def _journey(journey: Journey, verified: JourneyVerification) -> JourneyOut:
    return JourneyOut(
        origin=journey.origin,
        destination=journey.destination,
        journey_type=journey.journey_type,
        transfer_count=journey.transfer_count,
        transfer_stops=list(journey.transfer_stops),
        stop_hops=journey.stop_hops,
        legs=[
            LegOut(
                route_id=leg.route_id,
                category=leg.category,
                board_stop=leg.board_stop,
                alight_stop=leg.alight_stop,
                stops=[
                    LegStopOut(
                        stop_name=stop.stop_name,
                        stop_sequence=stop.stop_sequence,
                        coord_status=stop.coord_status,
                        source_line=stop.source_line,
                    )
                    for stop in leg.stops
                ],
                verification=_verification(verification),
            )
            for leg, verification in zip(journey.legs, verified.legs, strict=True)
        ],
        verification=_verification(verified.journey),
    )


def _verification(verification: Verification) -> VerificationOut:
    return VerificationOut(
        label=verification.label,
        reasons=list(verification.reasons),
        coordinate_statuses=dict(verification.coordinate_statuses),
        feedback=verification.feedback,
        direction_policy=verification.direction_policy,
    )
