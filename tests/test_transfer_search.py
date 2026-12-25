import random
from collections import Counter
from dataclasses import replace

import pytest

from raah_sathi.data import load_karachi_dataset
from raah_sathi.routing import JourneyType, build_network, find_journeys


def summary(journeys):
    return [
        [(leg.route_id, leg.board_stop, leg.alight_stop) for leg in journey.legs]
        for journey in journeys
    ]


# One transfer


def test_one_transfer_at_a_shared_stop(network):
    (journey,) = find_journeys(network(R1="A B T C", R2="X T D E"), "A", "E")
    assert journey.journey_type is JourneyType.ONE_TRANSFER
    assert journey.transfer_stops == ("T",)
    assert journey.stop_hops == 4
    assert summary([journey]) == [[("R1", "A", "T"), ("R2", "T", "E")]]
    assert [[s.stop_name for s in leg.stops] for leg in journey.legs] == [
        ["A", "B", "T"],
        ["T", "D", "E"],
    ]


@pytest.mark.parametrize(
    "routes",
    [
        {"R1": "A B", "R2": "C D"},  # nothing shared
        {"R1": "A Saddar", "R2": "Sadar D"},  # similar names are not the same stop
        {"R1": "T A", "R2": "T D"},  # the shared stop is before the origin
        {"R1": "A T", "R2": "D T"},  # the shared stop is after the destination
    ],
)
def test_invalid_transfers_are_rejected(network, routes):
    assert find_journeys(network(**routes), "A", "D") == ()


def test_equal_coordinates_do_not_make_a_transfer(network):
    rows = [
        replace(stop, latitude=1.0, longitude=2.0, coord_status="estimated")
        for route in network(R1="A T1", R2="T2 D").routes.values()
        for stop in route.stops
    ]
    assert find_journeys(build_network(rows), "A", "D") == ()


def test_same_routes_give_one_result_with_the_best_transfer(network):
    routes = network(R1="A S T U", R2="S X T Y U D")
    assert summary(find_journeys(routes, "A", "D")) == [[("R1", "A", "U"), ("R2", "U", "D")]]


def test_equal_transfer_points_are_chosen_by_name(network):
    routes = network(R1="A T S", R2="T S D")
    (journey,) = find_journeys(routes, "A", "D")
    assert journey.transfer_stops == ("S",)


# Two transfers


def test_two_transfers_at_shared_stops(network):
    (journey,) = find_journeys(network(R1="A P", R2="P M Q", R3="Q D"), "A", "D")
    assert journey.journey_type is JourneyType.TWO_TRANSFERS
    assert journey.transfer_stops == ("P", "Q")
    assert journey.stop_hops == 4
    assert summary([journey]) == [[("R1", "A", "P"), ("R2", "P", "Q"), ("R3", "Q", "D")]]


def test_middle_leg_must_also_run_forward(network):
    assert find_journeys(network(R1="A P", R2="Q M P", R3="Q D"), "A", "D") == ()


def test_more_than_two_transfers_are_never_returned(network):
    routes = network(R1="A P", R2="P Q", R3="Q R", R4="R D")
    assert find_journeys(routes, "A", "D") == ()
    with pytest.raises(ValueError, match="max_transfers"):
        find_journeys(routes, "A", "D", max_transfers=3)


def test_a_route_is_never_used_twice(network):
    # The only way would be R1, then R2, then R1 again.
    assert find_journeys(network(R1="C D A B", R2="B C"), "A", "D") == ()


# Choosing and ranking


def test_more_transfers_only_appear_when_fewer_are_impossible(network):
    direct = {"R1": "A X Y Z D"}
    one = {"R2": "A T", "R3": "T D"}
    two = {"R4": "A P", "R5": "P Q", "R6": "Q D"}
    for routes, transfers in ((direct | one | two, 0), (one | two, 1), (two, 2)):
        journeys = find_journeys(network(**routes), "A", "D")
        assert {journey.transfer_count for journey in journeys} == {transfers}


def test_max_transfers_limits_the_search(network):
    routes = network(R1="A P", R2="P Q", R3="Q D")
    assert find_journeys(routes, "A", "D", max_transfers=1) == ()
    assert find_journeys(routes, "A", "P", max_transfers=0)[0].transfer_count == 0


def test_ranking_and_limit(network):
    routes = network(R9="A T", R1="A X T", R5="T D", R2="A Y T")
    expected = [["R9", "R5"], ["R1", "R5"], ["R2", "R5"]]
    for limit in (10, 2, 1):
        journeys = find_journeys(routes, "A", "D", limit=limit)
        assert [[leg.route_id for leg in j.legs] for j in journeys] == expected[:limit]


# The supplied dataset


def expected_options(positions, origin, destination):
    """All options with the fewest transfers, worked out from stop numbers alone.

    Returns the lowest number of listed stops for each sequence of routes.
    """
    starts = [r for r, stops in positions.items() if origin in stops]
    ends = [r for r, stops in positions.items() if destination in stops]
    best = {}

    def add(routes, hops):
        best[routes] = min(hops, best.get(routes, hops))

    def ride(route, board, alight):
        stops = positions[route]
        if board in stops and alight in stops and stops[board] < stops[alight]:
            return stops[alight] - stops[board]
        return None

    for first in starts:
        if hops := ride(first, origin, destination):
            add((first,), hops)
    if best:
        return best
    for first in starts:
        for last in ends:
            for stop in positions[first]:
                a, b = ride(first, origin, stop), ride(last, stop, destination)
                if first != last and a and b:
                    add((first, last), a + b)
    if best:
        return best
    for first in starts:
        for p in positions[first]:
            if not (a := ride(first, origin, p)):
                continue
            for middle in positions:
                if p not in positions[middle]:
                    continue
                for q in positions[middle]:
                    if not (b := ride(middle, p, q)):
                        continue
                    for last in ends:
                        c = ride(last, q, destination)
                        if c and len({first, middle, last}) == 3:
                            add((first, middle, last), a + b + c)
    return best


def test_real_results_match_an_independent_search(real):
    dataset, routes = real
    positions = {}
    for row in dataset.rows:
        positions.setdefault(row.route_id, {})[row.stop_name] = row.stop_sequence
    names = sorted(routes.route_ids_by_stop)
    chosen = random.Random(9)
    tiers = Counter()
    for _ in range(1500):
        origin, destination = chosen.sample(names, 2)
        expected = expected_options(positions, origin, destination)
        journeys = find_journeys(routes, origin, destination, limit=100_000)
        found = {tuple(leg.route_id for leg in j.legs): j.stop_hops for j in journeys}
        assert found == expected, (origin, destination)
        assert len(found) == len(journeys)
        tiers[journeys[0].transfer_count if journeys else None] += 1
    assert min(tiers[0], tiers[1], tiers[2], tiers[None]) > 40


def test_real_journeys_are_valid(real):
    dataset, routes = real
    by_line = {row.source_line: row for row in dataset.rows}
    names = sorted(routes.route_ids_by_stop)
    chosen = random.Random(4)
    for _ in range(3000):
        origin, destination = chosen.sample(names, 2)
        journeys = find_journeys(routes, origin, destination)
        assert len(journeys) <= 10
        assert list(journeys) == sorted(journeys, key=lambda j: j.sort_key)
        for journey in journeys:
            assert (journey.origin, journey.destination) == (origin, destination)
            assert len({leg.route_id for leg in journey.legs}) == len(journey.legs) <= 3
            visited = [origin]
            for leg in journey.legs:
                assert leg.board_stop == visited[-1]
                assert {stop.route_id for stop in leg.stops} == {leg.route_id}
                assert all(by_line[stop.source_line] == stop for stop in leg.stops)
                first = leg.stops[0].stop_sequence
                assert [s.stop_sequence for s in leg.stops] == [
                    first + i for i in range(len(leg.stops))
                ]
                visited += [stop.stop_name for stop in leg.stops[1:]]
            assert len(visited) == len(set(visited))


def test_same_input_gives_the_same_result(real):
    _, routes = real
    again = build_network(reversed(load_karachi_dataset().rows))
    for pair in (("Tower", "Safoora Goth"), ("Saddar", "Orangi 5"), ("Malir Halt", "Keamari")):
        assert find_journeys(routes, *pair) == find_journeys(again, *pair) != ()
