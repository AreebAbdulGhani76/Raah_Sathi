"""Store a validated dataset and read it back."""

from pathlib import Path

from sqlalchemy import insert, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from raah_sathi.data import Dataset
from raah_sathi.db.tables import DatasetVersion, RouteStop, StopRecord
from raah_sathi.models import SourceRow


class StoredDataError(RuntimeError):
    """The database does not hold the expected dataset."""


def import_dataset(session: Session, dataset: Dataset) -> bool:
    """Store a dataset version. Return False if that version was already stored.

    The caller commits. Stored rows are compared with the source either way.
    """
    report = dataset.report
    is_new = _version_id(session, report.sha256) is None
    if is_new:
        version = DatasetVersion(
            sha256=report.sha256,
            source_file=Path(report.source).name,
            row_count=report.row_count,
            route_count=report.route_count,
            stop_count=report.stop_count,
        )
        session.add(version)
        session.flush()

        names = list(dict.fromkeys(row.stop_name for row in dataset.rows))
        session.execute(
            pg_insert(StopRecord).on_conflict_do_nothing(index_elements=["name"]),
            [{"name": name} for name in names],
        )
        stop_ids = dict(session.execute(select(StopRecord.name, StopRecord.id)).all())
        session.execute(
            insert(RouteStop),
            [
                {
                    "dataset_version_id": version.id,
                    "source_line": row.source_line,
                    "route_id": row.route_id,
                    "category": row.category,
                    "stop_sequence": row.stop_sequence,
                    "stop_id": stop_ids[row.stop_name],
                    "latitude": row.latitude,
                    "longitude": row.longitude,
                    "coord_status": row.coord_status,
                }
                for row in dataset.rows
            ],
        )

    if load_rows(session, report.sha256) != dataset.rows:
        raise StoredDataError("The stored rows do not match the source CSV")
    return is_new


def load_rows(session: Session, sha256: str) -> tuple[SourceRow, ...]:
    """Read one dataset version, in source order."""
    version_id = _version_id(session, sha256)
    if version_id is None:
        raise StoredDataError(f"Dataset version {sha256} has not been imported")
    found = session.execute(
        select(
            RouteStop.source_line,
            RouteStop.route_id,
            RouteStop.category,
            RouteStop.stop_sequence,
            StopRecord.name,
            RouteStop.latitude,
            RouteStop.longitude,
            RouteStop.coord_status,
        )
        .join(StopRecord, StopRecord.id == RouteStop.stop_id)
        .where(RouteStop.dataset_version_id == version_id)
        .order_by(RouteStop.source_line)
    )
    return tuple(SourceRow(*row) for row in found)


def _version_id(session: Session, sha256: str) -> int | None:
    return session.scalar(select(DatasetVersion.id).where(DatasetVersion.sha256 == sha256))
