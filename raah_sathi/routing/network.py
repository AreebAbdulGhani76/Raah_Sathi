"""Ordered routes, built once from source rows.

Stops are identified by their exact canonical name. Coordinates are never used here.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType

from raah_sathi.models import SourceRow


class RouteDataError(ValueError):
    """The rows do not form usable routes."""


class DirectionPolicy(StrEnum):
    """Which way a bus may be ridden along its listed stops.

    The dataset does not say whether buses also run in reverse. Any other policy needs
    product approval, and every journey that relies on it must say direction_unverified.
    """

    LISTED_ORDER = "listed_order"


@dataclass(frozen=True)
class Route:
    route_id: str
    category: str
    stops: tuple[SourceRow, ...]  # ordered by stop_sequence

    def segment(self, origin: str, destination: str) -> tuple[SourceRow, ...] | None:
        """The listed stops from origin to destination, both included.

        None if the route does not list the destination after the origin. If a stop is listed
        more than once, this is the shortest such segment, and the earliest of equals.
        """
        if origin == destination:
            return None
        best = None
        start = None
        for index, stop in enumerate(self.stops):
            if stop.stop_name == origin:
                start = index
            elif stop.stop_name == destination and start is not None:
                if best is None or index - start < best[1] - best[0]:
                    best = (start, index)
        return self.stops[best[0] : best[1] + 1] if best else None


@dataclass(frozen=True)
class RouteNetwork:
    routes: Mapping[str, Route]  # by route_id
    route_ids_by_stop: Mapping[str, tuple[str, ...]]  # by exact stop name
    direction_policy: DirectionPolicy

    def routes_at(self, stop_name: str) -> tuple[Route, ...]:
        """Every route that lists the stop, in a stable order."""
        return tuple(self.routes[i] for i in self.route_ids_by_stop.get(stop_name, ()))


def build_network(
    rows: Iterable[SourceRow],
    direction_policy: DirectionPolicy | str = DirectionPolicy.LISTED_ORDER,
) -> RouteNetwork:
    policy = DirectionPolicy(direction_policy)  # rejects unknown policies
    grouped: dict[str, list[SourceRow]] = {}
    for row in rows:
        grouped.setdefault(row.route_id, []).append(row)
    if not grouped:
        raise RouteDataError("There are no routes")

    routes = {route_id: _route(route_id, grouped[route_id]) for route_id in sorted(grouped)}
    index: dict[str, list[str]] = {}
    for route in routes.values():
        for name in dict.fromkeys(stop.stop_name for stop in route.stops):
            index.setdefault(name, []).append(route.route_id)
    return RouteNetwork(
        MappingProxyType(routes),
        MappingProxyType({name: tuple(route_ids) for name, route_ids in index.items()}),
        policy,
    )


def _route(route_id: str, rows: list[SourceRow]) -> Route:
    stops = tuple(sorted(rows, key=lambda row: row.stop_sequence))
    # A gap would make two stops look adjacent although one between them is unknown.
    if [stop.stop_sequence for stop in stops] != list(range(1, len(stops) + 1)):
        raise RouteDataError(f"Route {route_id} has repeated or missing stop_sequence numbers")
    if len({stop.category for stop in stops}) > 1:
        raise RouteDataError(f"Route {route_id} has more than one category")
    return Route(route_id, stops[0].category, stops)
