"""Canonical stops, taken only from source rows.

A stop's identity is its exact source name. Names that look alike or share coordinates
stay separate stops.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from raah_sathi.models import SourceRow


@dataclass(frozen=True)
class Stop:
    name: str
    occurrences: tuple[SourceRow, ...]  # every source row that lists this stop

    @property
    def route_ids(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(row.route_id for row in self.occurrences))


@dataclass(frozen=True)
class StopCatalogue:
    stops: Mapping[str, Stop]

    def get(self, name: str) -> Stop | None:
        """Find a stop by its exact canonical name."""
        return self.stops.get(name)


def build_catalogue(rows: Iterable[SourceRow]) -> StopCatalogue:
    occurrences: dict[str, list[SourceRow]] = {}
    for row in rows:
        occurrences.setdefault(row.stop_name, []).append(row)
    return StopCatalogue(
        MappingProxyType({name: Stop(name, tuple(found)) for name, found in occurrences.items()})
    )
