import pytest

from raah_sathi.routing import (
    JourneyType,
    SameStopError,
    UnknownStopError,
    find_direct_journeys,
)


def route_ids(journeys):
    return [journey.legs[0].route_id for journey in journeys]


def test_direct_journey_has_one_traceable_leg(network):
    (journey,) = find_direct_journeys(network(R="A B C D"), "B", "D")
    assert journey.journey_type is JourneyType.DIRECT
    assert (journey.origin, journey.destination) == ("B", "D")
    assert (journey.transfer_count, journey.transfer_stops, journey.stop_hops) == (0, (), 2)
    (leg,) = journey.legs
    assert (leg.route_id, leg.category) == ("R", "Mini Bus")
    assert (leg.board_stop, leg.alight_stop) == ("B", "D")
    assert [(s.stop_name, s.source_line) for s in leg.stops] == [("B", 3), ("C", 4), ("D", 5)]


def test_no_direct_journey_gives_no_result(network):
    assert find_direct_journeys(network(R="A B", S="B C"), "A", "C") == ()


def test_reverse_direction_gives_no_result(network):
    assert find_direct_journeys(network(R="A B C"), "C", "A") == ()


def test_only_routes_in_the_right_direction_are_returned(network):
    assert route_ids(find_direct_journeys(network(R="A B", S="B A"), "A", "B")) == ["R"]


def test_fewer_listed_stops_first_then_route_id(network):
    routes = network(Z="A B", LONG="A X Y B", M="A X B", K="A Y B")
    assert route_ids(find_direct_journeys(routes, "A", "B")) == ["Z", "K", "M", "LONG"]


def test_limit_keeps_the_best_results(network):
    routes = network(Z="A B", LONG="A X Y B", M="A X B")
    assert route_ids(find_direct_journeys(routes, "A", "B", limit=2)) == ["Z", "M"]
    with pytest.raises(ValueError, match="limit"):
        find_direct_journeys(routes, "A", "B", limit=0)


def test_a_route_appears_once_even_if_it_repeats_a_stop(network):
    (journey,) = find_direct_journeys(network(LOOP="A X B Y A B"), "A", "B")
    assert [stop.stop_sequence for stop in journey.legs[0].stops] == [5, 6]


def test_unknown_or_unresolved_stops_are_errors(network):
    routes = network(R="Tower B")
    for origin, destination in (("tower", "B"), ("Tower", "Nowhere"), ("", "B")):
        with pytest.raises(UnknownStopError):
            find_direct_journeys(routes, origin, destination)


def test_same_origin_and_destination_is_an_error(network):
    with pytest.raises(SameStopError):
        find_direct_journeys(network(R="A B"), "A", "A")


def test_real_results_match_the_source_rows_for_every_pair(real):
    """Works out every direct connection from the raw rows and compares both ways."""
    dataset, routes = real
    expected = {}
    for start in dataset.rows:
        for end in routes.routes[start.route_id].stops:
            if end.stop_sequence > start.stop_sequence:
                hops = end.stop_sequence - start.stop_sequence
                pair = (start.stop_name, end.stop_name)
                expected.setdefault(pair, []).append((hops, start.route_id))
    assert len(expected) > 10_000

    by_line = {row.source_line: row for row in dataset.rows}
    names = sorted(routes.route_ids_by_stop)
    for origin in names:
        for destination in names:
            if origin == destination:
                continue
            journeys = find_direct_journeys(routes, origin, destination, limit=52)
            found = [(j.stop_hops, j.legs[0].route_id) for j in journeys]
            assert found == sorted(expected.get((origin, destination), []))
            for journey in journeys:
                stops = journey.legs[0].stops
                assert all(by_line[stop.source_line] == stop for stop in stops)
                first = stops[0].stop_sequence
                assert [s.stop_sequence for s in stops] == list(range(first, first + len(stops)))
