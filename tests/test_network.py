from dataclasses import replace

import pytest

from raah_sathi.models import SourceRow
from raah_sathi.routing import DirectionPolicy, RouteDataError, build_network


def rows(route_id, *names, category="Mini Bus", first_line=2):
    return [
        SourceRow(first_line + i, route_id, category, i + 1, name, None, None, "missing")
        for i, name in enumerate(names)
    ]


def segment(network, route_id, origin, destination):
    found = network.routes[route_id].segment(origin, destination)
    return found and [stop.stop_name for stop in found]


# Order


def test_stops_are_ordered_by_number_not_by_file_or_text():
    names = [f"Stop {i}" for i in range(1, 13)]
    network = build_network(reversed(rows("R", *names)))
    assert [stop.stop_name for stop in network.routes["R"].stops] == names


def test_interleaved_routes_are_separated():
    a, b = rows("A", "X", "Y"), rows("B", "Y", "Z", category="Coach")
    network = build_network([a[0], b[0], a[1], b[1]])
    assert segment(network, "A", "X", "Y") == ["X", "Y"]
    assert segment(network, "B", "Y", "Z") == ["Y", "Z"]
    assert network.routes["B"].category == "Coach"


def test_route_ids_stay_text():
    network = build_network(rows("007", "X", "Y") + rows("7", "X", "Z"))
    assert list(network.routes) == ["007", "7"]


@pytest.mark.parametrize("sequence", [1, 0, 3, 5])
def test_repeated_or_missing_numbers_are_rejected(sequence):
    first, second, third = rows("R", "X", "Y", "Z")
    with pytest.raises(RouteDataError, match="R has repeated or missing"):
        build_network([first, replace(second, stop_sequence=sequence), third])


def test_mixed_categories_and_empty_data_are_rejected():
    first, second = rows("R", "X", "Y")
    with pytest.raises(RouteDataError, match="more than one category"):
        build_network([first, replace(second, category="Coach")])
    with pytest.raises(RouteDataError, match="no routes"):
        build_network([])


# Index


def test_index_lists_every_route_at_a_stop():
    network = build_network(rows("B", "X", "Y") + rows("A", "Y", "Z"))
    assert [route.route_id for route in network.routes_at("Y")] == ["A", "B"]
    assert [route.route_id for route in network.routes_at("X")] == ["B"]
    assert network.routes_at("Unknown") == ()


def test_index_uses_exact_names_even_at_equal_coordinates():
    a, b = rows("A", "X", "Saddar"), rows("B", "Sadar", "Z")
    same_place = {"latitude": 1.0, "longitude": 2.0, "coord_status": "estimated"}
    network = build_network(replace(row, **same_place) for row in a + b)
    assert network.route_ids_by_stop["Saddar"] == ("A",)
    assert network.route_ids_by_stop["Sadar"] == ("B",)
    assert "saddar" not in network.route_ids_by_stop


def test_network_does_not_depend_on_row_order(real):
    dataset, network = real
    assert build_network(reversed(dataset.rows)) == network


def test_network_cannot_be_changed(real):
    _, network = real
    with pytest.raises(TypeError):
        network.routes["new"] = None


# Direction


def test_listed_order_is_the_default_and_only_policy(real):
    assert real[1].direction_policy is DirectionPolicy.LISTED_ORDER
    assert list(DirectionPolicy) == ["listed_order"]
    assert build_network(rows("R", "X", "Y"), "listed_order").direction_policy == "listed_order"
    with pytest.raises(ValueError, match="both_directions"):
        build_network(rows("R", "X", "Y"), "both_directions")


def test_segment_is_contiguous_and_forward_only():
    network = build_network(rows("R", "A", "B", "C", "D"))
    assert segment(network, "R", "A", "C") == ["A", "B", "C"]
    assert segment(network, "R", "C", "D") == ["C", "D"]
    assert segment(network, "R", "C", "A") is None


def test_segment_needs_two_different_listed_stops():
    network = build_network(rows("R", "A", "B"))
    assert segment(network, "R", "A", "A") is None
    assert segment(network, "R", "A", "Unknown") is None
    assert segment(network, "R", "Unknown", "B") is None


def test_repeated_stop_uses_the_shortest_forward_segment():
    network = build_network(rows("LOOP", "A", "B", "C", "A", "D", "B"))
    assert segment(network, "LOOP", "A", "B") == ["A", "B"]
    assert segment(network, "LOOP", "A", "D") == ["A", "D"]
    assert segment(network, "LOOP", "D", "B") == ["D", "B"]
    assert segment(network, "LOOP", "C", "A") == ["C", "A"]
    assert network.route_ids_by_stop["A"] == ("LOOP",)


# The supplied dataset


def test_real_network_holds_every_source_row(real):
    dataset, network = real
    assert len(network.routes) == 52
    assert len(network.route_ids_by_stop) == 563
    stops = [stop for route in network.routes.values() for stop in route.stops]
    assert sorted(stops, key=lambda row: row.source_line) == list(dataset.rows)


def test_real_routes_run_forward_only(real):
    for route in real[1].routes.values():
        first, last = route.stops[0].stop_name, route.stops[-1].stop_name
        assert route.segment(first, last) == route.stops
        assert route.segment(last, first) is None
