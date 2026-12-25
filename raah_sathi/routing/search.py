"""Journey search over the route network. Nothing here guesses: no route means no result.

Buses are only changed at a stop that both routes list under the same exact name. Similar
names and nearby coordinates never make a transfer.
"""

from collections.abc import Iterable, Iterator

from raah_sathi.models import SourceRow
from raah_sathi.routing.journeys import Journey, Leg
from raah_sathi.routing.network import Route, RouteNetwork

DEFAULT_LIMIT = 10
MAX_TRANSFERS = 2

Segment = tuple[SourceRow, ...]


class UnknownStopError(ValueError):
    """The name is not a canonical stop. Resolve passenger text with stop matching first."""


class SameStopError(ValueError):
    """The origin and destination are the same stop."""


def find_journeys(
    network: RouteNetwork,
    origin: str,
    destination: str,
    max_transfers: int = MAX_TRANSFERS,
    limit: int = DEFAULT_LIMIT,
) -> tuple[Journey, ...]:
    """The journeys with the fewest transfers, best first, up to the limit.

    Journeys with more transfers are only searched for when there is none with fewer.
    """
    _check_request(network, origin, destination, limit)
    if not 0 <= max_transfers <= MAX_TRANSFERS:
        raise ValueError(f"max_transfers must be between 0 and {MAX_TRANSFERS}")
    for search in (_direct, _one_transfer, _two_transfers)[: max_transfers + 1]:
        if journeys := _best(search(network, origin, destination), limit):
            return journeys
    return ()


def find_direct_journeys(
    network: RouteNetwork, origin: str, destination: str, limit: int = DEFAULT_LIMIT
) -> tuple[Journey, ...]:
    """Every route that lists the destination after the origin, best first, up to the limit."""
    return find_journeys(network, origin, destination, max_transfers=0, limit=limit)


def _check_request(network: RouteNetwork, origin: str, destination: str, limit: int) -> None:
    for name in (origin, destination):
        if name not in network.route_ids_by_stop:
            raise UnknownStopError(f"{name!r} is not a canonical stop name")
    if origin == destination:
        raise SameStopError(f"The origin and destination are both {origin!r}")
    if limit < 1:
        raise ValueError("limit must be at least 1")


def _direct(network: RouteNetwork, origin: str, destination: str) -> Iterator[Journey]:
    for route in network.routes_at(origin):
        if stops := route.segment(origin, destination):
            yield Journey((_leg(route, stops),))


def _one_transfer(network: RouteNetwork, origin: str, destination: str) -> Iterator[Journey]:
    last_legs = _legs_to(network, destination)
    for first, from_origin in _legs_from(network, origin):
        for last, to_destination in last_legs:
            if first.route_id == last.route_id:
                continue
            for transfer in from_origin.keys() & to_destination.keys():
                stops = (from_origin[transfer], to_destination[transfer])
                if _visits_each_stop_once(stops):
                    yield Journey((_leg(first, stops[0]), _leg(last, stops[1])))


def _two_transfers(network: RouteNetwork, origin: str, destination: str) -> Iterator[Journey]:
    first_legs = _legs_from(network, origin)
    last_legs = _legs_to(network, destination)
    for middle in network.routes.values():
        names = {stop.stop_name for stop in middle.stops}
        for first, from_origin in first_legs:
            boarding = names & from_origin.keys()
            if first.route_id == middle.route_id or not boarding:
                continue
            for last, to_destination in last_legs:
                if last.route_id in (first.route_id, middle.route_id):
                    continue
                for alight in names & to_destination.keys():
                    for board in boarding:
                        ride = middle.segment(board, alight)
                        if not ride:
                            continue
                        stops = (from_origin[board], ride, to_destination[alight])
                        if _visits_each_stop_once(stops):
                            routes = (first, middle, last)
                            yield Journey(tuple(map(_leg, routes, stops)))


def _legs_from(network: RouteNetwork, origin: str) -> list[tuple[Route, dict[str, Segment]]]:
    """For each route at the origin, the ride to every stop it can reach."""
    return [
        (route, _segments(route, ((origin, stop.stop_name) for stop in route.stops), 1))
        for route in network.routes_at(origin)
    ]


def _legs_to(network: RouteNetwork, destination: str) -> list[tuple[Route, dict[str, Segment]]]:
    """For each route at the destination, the ride from every stop that reaches it."""
    return [
        (route, _segments(route, ((stop.stop_name, destination) for stop in route.stops), 0))
        for route in network.routes_at(destination)
    ]


def _segments(route: Route, pairs: Iterable[tuple[str, str]], key: int) -> dict[str, Segment]:
    return {pair[key]: stops for pair in pairs if (stops := route.segment(*pair))}


def _leg(route: Route, stops: Segment) -> Leg:
    return Leg(route.route_id, route.category, stops)


def _visits_each_stop_once(legs: tuple[Segment, ...]) -> bool:
    names = [stop.stop_name for stop in legs[0]]
    for stops in legs[1:]:
        names += [stop.stop_name for stop in stops[1:]]  # the first is the transfer stop
    return len(names) == len(set(names))


def _best(journeys: Iterable[Journey], limit: int) -> tuple[Journey, ...]:
    """Keep one journey for each sequence of routes, then rank.

    Two routes often share several stops in a row. Changing at any of them is the same option
    for a passenger, so only the best transfer point is kept.
    """
    best: dict[tuple[str, ...], Journey] = {}
    for journey in journeys:
        routes = tuple(leg.route_id for leg in journey.legs)
        if routes not in best or journey.sort_key < best[routes].sort_key:
            best[routes] = journey
    return tuple(sorted(best.values(), key=lambda journey: journey.sort_key)[:limit])
