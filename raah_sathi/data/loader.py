"""Read and validate the source CSV. The file is never written to.

Any error rejects the whole file, so partial data is never loaded. All problems are
collected first, so one report shows everything that needs fixing.
"""

import csv
import hashlib
import io
import re
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from raah_sathi.data.report import Issue, ValidationReport
from raah_sathi.models import SourceRow

RAW_CSV_PATH = Path(__file__).resolve().parents[2] / "data" / "raw" / "karachi_local_buses.csv"

COLUMNS = [
    "route_id",
    "category",
    "stop_sequence",
    "stop_name",
    "latitude",
    "longitude",
    "coord_status",
]
REQUIRED = ("route_id", "category", "stop_sequence", "stop_name", "coord_status")
CATEGORIES = {"Mini Bus", "Coach", "Other Bus"}
COORD_STATUSES = {"geocoded_unverified", "estimated", "missing"}
COORDINATE_LIMITS = {"latitude": 90, "longitude": 180}

# Facts about the supplied file version (PRD section 5.2). Update them only when a new
# version of the CSV has been inspected and approved.
BASELINE_SHA256 = "ce4344cc1cdb952f380d4c7fe375c0f0daef3e3e57f30277d15b11f5bc2e0452"
BASELINE_ROWS, BASELINE_ROUTES, BASELINE_STOPS = 1279, 52, 563


class DataError(ValueError):
    """The source data is unusable; the application must not start."""

    def __init__(self, report: ValidationReport):
        super().__init__(report.to_text())
        self.report = report


@dataclass(frozen=True)
class Dataset:
    rows: tuple[SourceRow, ...]  # in file order
    report: ValidationReport


def load_karachi_dataset(path: Path = RAW_CSV_PATH, *, now: datetime | None = None) -> Dataset:
    """Load the only approved route source and compare it with the inspected baseline."""
    if path.name != RAW_CSV_PATH.name:
        report = ValidationReport(str(path), now or datetime.now(UTC))
        report.errors.append(Issue(None, f"The route source must be {RAW_CSV_PATH.name}"))
        raise DataError(report)

    dataset = load_csv(path, now=now)
    report = dataset.report
    for label, found, expected in (
        ("rows", report.row_count, BASELINE_ROWS),
        ("routes", report.route_count, BASELINE_ROUTES),
        ("stop names", report.stop_count, BASELINE_STOPS),
    ):
        if found != expected:
            report.errors.append(Issue(None, f"Expected {expected} {label}, found {found}"))
    if report.errors:
        raise DataError(report)
    if report.sha256 != BASELINE_SHA256:
        report.warnings.append(
            Issue(None, "The file checksum differs from the inspected baseline version")
        )
    return dataset


def load_csv(path: Path, *, now: datetime | None = None) -> Dataset:
    """Load a CSV in the source format, or raise DataError with a full report."""
    report = ValidationReport(str(path), now or datetime.now(UTC))
    rows: list[SourceRow] = []
    try:
        content = path.read_bytes()
        report.sha256 = hashlib.sha256(content).hexdigest()
        text = content.decode("utf-8-sig")
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        _read_rows(reader, rows, report)
    except (OSError, UnicodeError, csv.Error) as error:
        report.errors.append(Issue(None, f"Cannot read the file: {error}"))

    if report.errors:
        raise DataError(report)
    return Dataset(tuple(rows), report)


def _read_rows(reader, rows: list[SourceRow], report: ValidationReport) -> None:
    header = next(reader, [])
    if header != COLUMNS:
        report.errors.append(Issue(1, f"columns must be {COLUMNS}, found {header}"))
        return

    records: list[tuple[int, dict[str, str]]] = []
    for fields in reader:
        report.row_count += 1
        line = reader.line_num
        if not fields:
            report.errors.append(Issue(line, "the line is blank"))
        elif len(fields) != len(COLUMNS):
            report.errors.append(
                Issue(line, f"the row has {len(fields)} fields, expected {len(COLUMNS)}")
            )
        else:
            record = dict(zip(COLUMNS, fields, strict=True))
            records.append((line, record))
            row, problems = _parse(line, record)
            report.errors.extend(Issue(line, problem) for problem in problems)
            if row:
                rows.append(row)

    if not report.row_count:
        report.errors.append(Issue(None, "the file has no rows"))

    _check_routes(records, report)
    report.errors.sort(key=lambda issue: issue.line or float("inf"))
    report.route_count = len({r["route_id"] for _, r in records if r["route_id"]})
    report.stop_count = len({r["stop_name"] for _, r in records if r["stop_name"]})
    report.category_counts = dict(Counter(r["category"] for _, r in records))
    report.coord_status_counts = dict(Counter(r["coord_status"] for _, r in records))
    report.missing_coordinates = [r for r in rows if r.coord_status == "missing"]


def _parse(line: int, record: dict[str, str]) -> tuple[SourceRow | None, list[str]]:
    problems = []
    for column in REQUIRED:
        value = record[column]
        if not value.strip():
            problems.append(f"{column} is blank")
        elif value != value.strip():
            problems.append(f"{column} {value!r} has outer spaces")
        elif column == "category" and value not in CATEGORIES:
            problems.append(f"unknown category {value!r}")
        elif column == "coord_status" and value not in COORD_STATUSES:
            problems.append(f"unknown coord_status {value!r}")
        elif column == "stop_sequence" and _sequence(value) is None:
            problems.append(f"stop_sequence {value!r} is not a whole number of 1 or more")

    coordinates: dict[str, float | None] = {}
    for column, limit in COORDINATE_LIMITS.items():
        value = record[column]
        coordinates[column] = None
        if record["coord_status"] == "missing":
            if value:
                problems.append(f"{column} is set but coord_status is missing")
        elif not re.fullmatch(r"[+-]?[0-9]+(\.[0-9]+)?", value):
            problems.append(f"{column} {value!r} is not a decimal number")
        elif abs(float(value)) > limit:
            problems.append(f"{column} {value} is outside -{limit} to {limit}")
        else:
            coordinates[column] = float(value)

    if problems:
        return None, problems
    return (
        SourceRow(
            source_line=line,
            route_id=record["route_id"],
            category=record["category"],
            stop_sequence=int(record["stop_sequence"]),
            stop_name=record["stop_name"],
            latitude=coordinates["latitude"],
            longitude=coordinates["longitude"],
            coord_status=record["coord_status"],
        ),
        [],
    )


def _sequence(value: str) -> int | None:
    return int(value) if re.fullmatch(r"[0-9]+", value) and int(value) > 0 else None


def _check_routes(records: list[tuple[int, dict[str, str]]], report: ValidationReport) -> None:
    """Check rules that involve several rows of one route, including otherwise invalid rows."""
    routes: dict[str, list[tuple[int, dict[str, str]]]] = {}
    for line, record in records:
        if record["route_id"].strip():
            routes.setdefault(record["route_id"], []).append((line, record))

    for route_id, members in routes.items():
        category = members[0][1]["category"]
        sequence_lines: dict[int, int] = {}
        name_lines: dict[str, int] = {}
        unreadable_sequence = False
        for line, record in members:
            if record["category"] != category:
                report.errors.append(Issue(line, f"route {route_id} has more than one category"))

            sequence = _sequence(record["stop_sequence"])
            if sequence is None:
                unreadable_sequence = True
            elif sequence in sequence_lines:
                report.errors.append(
                    Issue(
                        line,
                        f"route {route_id} has duplicate stop_sequence {sequence}, "
                        f"first used on line {sequence_lines[sequence]}",
                    )
                )
            else:
                sequence_lines[sequence] = line

            name = record["stop_name"]
            if name in name_lines:
                report.warnings.append(
                    Issue(
                        line,
                        f"route {route_id} lists stop {name!r} again, "
                        f"first listed on line {name_lines[name]}",
                    )
                )
            elif name:
                name_lines[name] = line

        # An unreadable sequence is already an error and would look like a gap here.
        if not unreadable_sequence and len(sequence_lines) != max(sequence_lines):
            report.errors.append(
                Issue(None, f"route {route_id} has a gap in its stop_sequence numbers")
            )
