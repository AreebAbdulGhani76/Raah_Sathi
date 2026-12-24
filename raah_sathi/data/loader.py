"""Read and validate the source CSV. The file is never written to."""

import math
from pathlib import Path

import pandas as pd

from raah_sathi.models import RawRoute, RawStop

RAW_CSV_PATH = Path(__file__).resolve().parents[2] / "data" / "raw" / "karachi_local_buses.csv"

COLUMNS = [
    "route_id", "category", "stop_sequence", "stop_name",
    "latitude", "longitude", "coord_status",
]
CATEGORIES = {"Mini Bus", "Coach", "Other Bus"}
COORD_STATUSES = {"geocoded_unverified", "estimated", "missing"}

# From the PRD section 4 audit; catches a file that is well formed but cut short.
EXPECTED_ROUTES, EXPECTED_ROWS, EXPECTED_STOP_NAMES = 52, 1279, 563


class DataError(ValueError):
    """The source data is unusable; the application must not start."""


def load_karachi_routes(path: Path = RAW_CSV_PATH) -> tuple[RawRoute, ...]:
    """Load the project dataset and check it against the audited counts."""
    routes = load_routes(path)
    names = [stop.stop_name for route in routes for stop in route.stops]
    for label, found, expected in (
        ("routes", len(routes), EXPECTED_ROUTES),
        ("rows", len(names), EXPECTED_ROWS),
        ("stop names", len(set(names)), EXPECTED_STOP_NAMES),
    ):
        if found != expected:
            raise DataError(f"{path}: expected {expected} {label}, found {found}")
    return routes


def load_routes(path: Path) -> tuple[RawRoute, ...]:
    """Load any CSV in the source format, or raise DataError. Never returns partial data."""
    frame = _read(path)
    rows_by_route: dict[str, list[RawStop]] = {}
    categories: dict[str, str] = {}

    for number, row in enumerate(frame.to_dict("records"), start=1):
        where = f"{path}, data row {number}"
        for column in ("route_id", "category", "stop_sequence", "stop_name", "coord_status"):
            if not row[column] or row[column] != row[column].strip():
                raise DataError(f"{where}: {column} is blank or has outer spaces")
        if row["category"] not in CATEGORIES:
            raise DataError(f"{where}: unknown category {row['category']!r}")
        if row["coord_status"] not in COORD_STATUSES:
            raise DataError(f"{where}: unknown coord_status {row['coord_status']!r}")

        route_id = row["route_id"]
        if categories.setdefault(route_id, row["category"]) != row["category"]:
            raise DataError(f"{where}: route {route_id} has more than one category")

        stops = rows_by_route.setdefault(route_id, [])
        sequence = _sequence(row["stop_sequence"], where)
        if sequence != len(stops) + 1:
            raise DataError(
                f"{where}: route {route_id} has sequence {sequence}, expected {len(stops) + 1}"
            )
        stops.append(
            RawStop(
                sequence=sequence,
                stop_name=row["stop_name"],
                latitude=_coordinate(row, "latitude", where),
                longitude=_coordinate(row, "longitude", where),
                coord_status=row["coord_status"],
            )
        )

    return tuple(
        RawRoute(route_id, categories[route_id], tuple(stops))
        for route_id, stops in rows_by_route.items()
    )


def _read(path: Path) -> pd.DataFrame:
    try:
        frame = pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    except (OSError, UnicodeError, pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        raise DataError(f"Cannot read {path}: {error}") from error
    if list(frame.columns) != COLUMNS:
        raise DataError(f"{path}: columns must be {COLUMNS}, found {list(frame.columns)}")
    if frame.empty:
        raise DataError(f"{path}: file has no rows")
    # pandas turns surplus leading fields into an index instead of raising.
    if not isinstance(frame.index, pd.RangeIndex):
        raise DataError(f"{path}: rows have more fields than the header")
    return frame


def _sequence(text: str, where: str) -> int:
    try:
        return int(text)
    except ValueError:
        raise DataError(f"{where}: stop_sequence {text!r} is not a whole number") from None


def _coordinate(row: dict[str, str], column: str, where: str) -> float | None:
    text = row[column]
    if row["coord_status"] == "missing":
        if text:
            raise DataError(f"{where}: {column} is set but coord_status is missing")
        return None
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value):
        raise DataError(f"{where}: {column} {text!r} is not a number")
    return value
