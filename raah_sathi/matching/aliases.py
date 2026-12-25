"""Alternative names for canonical stops, with where they came from and who reviewed them."""

import csv
from collections.abc import Collection, Iterable
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path

from raah_sathi.matching.normalization import normalize

ALIASES_PATH = Path(__file__).resolve().parents[2] / "data" / "aliases.csv"
COLUMNS = ["alias", "stop_name", "status", "source", "reviewed_by", "reviewed_at", "note"]


class AliasStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class AliasError(ValueError):
    """The alias file is unusable. The message lists every problem."""


@dataclass(frozen=True)
class Alias:
    alias: str
    stop_name: str  # exact canonical name
    status: AliasStatus
    source: str  # where the suggestion came from
    reviewed_by: str | None = None
    reviewed_at: date | None = None
    note: str | None = None


class AliasIndex:
    """Finds stops by approved alias. Pending and rejected aliases are ignored."""

    def __init__(self, aliases: Iterable[Alias]):
        self._targets: dict[str, tuple[str, ...]] = {}
        for alias in aliases:
            if alias.status is AliasStatus.APPROVED:
                key = normalize(alias.alias)
                found = {*self._targets.get(key, ()), alias.stop_name}
                self._targets[key] = tuple(sorted(found))

    def resolve(self, text: str) -> tuple[str, ...]:
        """Return the canonical names for an alias. More than one means it is ambiguous."""
        return self._targets.get(normalize(text), ())


def load_aliases(stop_names: Collection[str], path: Path = ALIASES_PATH) -> tuple[Alias, ...]:
    """Load the reviewed alias file, or raise AliasError. Never returns partial data."""
    try:
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.reader(file, strict=True)
            header = next(reader, [])
            records = [(reader.line_num, fields) for fields in reader]
    except (OSError, UnicodeError, csv.Error) as error:
        raise AliasError(f"Cannot read {path}: {error}") from error
    if header != COLUMNS:
        raise AliasError(f"{path}: columns must be {COLUMNS}, found {header}")

    aliases = []
    problems = []
    first_lines: dict[tuple[str, str], int] = {}
    for line, fields in records:
        if len(fields) != len(COLUMNS):
            problems.append(f"line {line}: found {len(fields)} fields, expected {len(COLUMNS)}")
            continue
        record = dict(zip(COLUMNS, fields, strict=True))
        found = _problems(record, stop_names)
        key = (normalize(record["alias"]), record["stop_name"])
        if key in first_lines:
            found.append(f"repeats the alias on line {first_lines[key]}")
        first_lines.setdefault(key, line)
        problems.extend(f"line {line}: {problem}" for problem in found)
        if not found:
            aliases.append(
                Alias(
                    alias=record["alias"],
                    stop_name=record["stop_name"],
                    status=AliasStatus(record["status"]),
                    source=record["source"],
                    reviewed_by=record["reviewed_by"] or None,
                    reviewed_at=_date(record["reviewed_at"]),
                    note=record["note"] or None,
                )
            )
    if problems:
        raise AliasError("\n".join([f"{path}:", *problems]))
    return tuple(aliases)


def _problems(record: dict[str, str], stop_names: Collection[str]) -> list[str]:
    problems = [
        f"{column} has outer spaces" for column, value in record.items() if value != value.strip()
    ]
    if not normalize(record["alias"]):
        problems.append("alias is blank")
    elif normalize(record["alias"]) == normalize(record["stop_name"]):
        problems.append("alias already matches its stop without being an alias")
    if record["stop_name"] not in stop_names:
        problems.append(f"{record['stop_name']!r} is not a canonical stop name")
    if not record["source"].strip():
        problems.append("source is blank")

    reviewed = (bool(record["reviewed_by"].strip()), bool(record["reviewed_at"].strip()))
    if record["status"] not in set(AliasStatus):
        problems.append(f"unknown status {record['status']!r}")
    elif record["status"] == AliasStatus.PENDING:
        if any(reviewed):
            problems.append("a pending alias cannot have review details")
    elif not all(reviewed):
        problems.append(f"an {record['status']} alias needs reviewed_by and reviewed_at")
    if reviewed[1] and _date(record["reviewed_at"]) is None:
        problems.append("reviewed_at must be a date such as 2026-12-25")
    return problems


def _date(value: str) -> date | None:
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None
