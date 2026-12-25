"""What a journey is made of. Every leg is an unbroken run of source rows on one route."""

from dataclasses import dataclass
from enum import StrEnum

from raah_sathi.models import SourceRow


class JourneyType(StrEnum):
    DIRECT = "direct"
    ONE_TRANSFER = "one_transfer"
    TWO_TRANSFERS = "two_transfers"


@dataclass(frozen=True)
class Leg:
    route_id: str
    category: str
    stops: tuple[SourceRow, ...]  # from boarding to alighting, both included

    @property
    def board_stop(self) -> str:
        return self.stops[0].stop_name

    @property
    def alight_stop(self) -> str:
        return self.stops[-1].stop_name


@dataclass(frozen=True)
class Journey:
    legs: tuple[Leg, ...]  # one to three

    @property
    def origin(self) -> str:
        return self.legs[0].board_stop

    @property
    def destination(self) -> str:
        return self.legs[-1].alight_stop

    @property
    def transfer_stops(self) -> tuple[str, ...]:
        return tuple(leg.alight_stop for leg in self.legs[:-1])

    @property
    def transfer_count(self) -> int:
        return len(self.legs) - 1

    @property
    def journey_type(self) -> JourneyType:
        return tuple(JourneyType)[self.transfer_count]

    @property
    def stop_hops(self) -> int:
        """Steps between listed stops. This is not a distance or a travel time."""
        return sum(len(leg.stops) - 1 for leg in self.legs)

    @property
    def sort_key(self) -> tuple:
        """Fewer transfers, then fewer listed stops, then a stable tie-breaker."""
        return (
            self.transfer_count,
            self.stop_hops,
            tuple(leg.route_id for leg in self.legs),
            self.transfer_stops,
        )
