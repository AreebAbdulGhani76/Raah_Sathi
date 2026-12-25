"""The outcome of validating one CSV file."""

from dataclasses import dataclass, field
from datetime import datetime

from raah_sathi.models import SourceRow


@dataclass(frozen=True)
class Issue:
    line: int | None  # None when the problem concerns the whole file or route
    message: str

    def __str__(self) -> str:
        return f"line {self.line}: {self.message}" if self.line else self.message


@dataclass
class ValidationReport:
    source: str
    validated_at: datetime
    sha256: str | None = None  # also the dataset version; None if the file is unreadable
    row_count: int = 0  # every data row found, including invalid ones
    route_count: int = 0
    stop_count: int = 0
    category_counts: dict[str, int] = field(default_factory=dict)
    coord_status_counts: dict[str, int] = field(default_factory=dict)
    missing_coordinates: list[SourceRow] = field(default_factory=list)
    errors: list[Issue] = field(default_factory=list)
    warnings: list[Issue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_text(self) -> str:
        lines = [
            f"Dataset validation: {'PASSED' if self.ok else 'FAILED'}",
            f"File: {self.source}",
            f"Version (SHA-256): {self.sha256 or 'unavailable'}",
            f"Validated at: {self.validated_at.isoformat(timespec='seconds')}",
            f"Rows: {self.row_count}",
            f"Routes: {self.route_count}",
            f"Stop names: {self.stop_count}",
        ]
        for title, counts in (
            ("Categories", self.category_counts),
            ("Coordinate status", self.coord_status_counts),
        ):
            lines.append(f"{title}: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
        for title, items in (
            (
                "Missing coordinates",
                [
                    f"line {r.source_line}: {r.route_id}, stop {r.stop_sequence}, {r.stop_name}"
                    for r in self.missing_coordinates
                ],
            ),
            ("Errors", self.errors),
            ("Warnings", self.warnings),
        ):
            lines.append(f"{title}: {len(items)}")
            lines.extend(f"  {item}" for item in items)
        return "\n".join(lines)
