"""Types shared by all modules."""

from dataclasses import dataclass


@dataclass(frozen=True)
class RawStop:
    """One source row. Names are as written in the CSV, before any alias or stop ID.

    Coordinates are unverified and must not be used for routing or merging stops.
    """

    sequence: int
    stop_name: str
    latitude: float | None
    longitude: float | None
    coord_status: str


@dataclass(frozen=True)
class RawRoute:
    route_id: str
    category: str
    stops: tuple[RawStop, ...]
