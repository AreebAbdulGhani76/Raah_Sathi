"""Tests against the separate Supabase test project. They drop and recreate its tables."""

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
from alembic import command
from sqlalchemy import func, inspect, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from raah_sathi.data import Dataset, load_csv, load_karachi_dataset
from raah_sathi.db.aliases import replace_aliases, stored_aliases
from raah_sathi.db.config import read_setting
from raah_sathi.db.datasets import StoredDataError, import_dataset, load_rows
from raah_sathi.db.tables import SCHEMA, DatasetVersion, RouteStop, StopAlias, StopRecord
from raah_sathi.matching import Alias, AliasStatus
from raah_sathi.stops import build_catalogue

FIXTURE = Path(__file__).parent / "fixtures" / "fake_routes.csv"
TABLES = {
    "dataset_versions",
    "stops",
    "route_stops",
    "stop_aliases",
    "feedback_reports",
    "report_decisions",
    "corrections",
    "reviewers",
}

pytestmark = pytest.mark.skipif(
    not read_setting("TEST_DATABASE_URL"), reason="TEST_DATABASE_URL is not set"
)


@pytest.fixture
def session(migrated):
    """A session whose changes are rolled back after the test."""
    with Session(migrated[1]) as session:
        yield session


@pytest.fixture(scope="module")
def imported(migrated):
    """One open transaction holding the fake routes, shared to save slow network round trips.

    It locks the tables, so the migrations must already have run.
    """
    with migrated[1].connect() as connection:
        connection.begin()  # without this, the commit below would be a real one
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            import_dataset(session, load_csv(FIXTURE))
            session.commit()
        yield connection


@pytest.fixture
def fake_session(imported):
    """A session that starts with the fake routes. Its changes are rolled back."""
    with Session(imported, join_transaction_mode="create_savepoint") as session:
        yield session


def test_migration_reverses_and_matches_the_models(migrated):
    config, engine = migrated
    if "left_after_downgrade" not in config.attributes:
        pytest.skip("The migrations already ran in an earlier test run")
    assert not TABLES & set(config.attributes["left_after_downgrade"])
    command.check(config)
    assert TABLES <= set(inspect(engine).get_table_names(schema=SCHEMA))


def test_every_table_is_private(session):
    found = session.execute(
        text(
            "SELECT relname, relrowsecurity FROM pg_class"
            " WHERE relkind = 'r' AND relnamespace = CAST(:schema AS regnamespace)"
        ),
        {"schema": SCHEMA},
    ).all()
    assert {name for name, _ in found} == TABLES | {"alembic_version"}
    assert all(row_security for _, row_security in found)
    roles = session.scalars(
        text(
            "SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated')"
            " AND has_schema_privilege(rolname, :schema, 'USAGE')"
        ),
        {"schema": SCHEMA},
    ).all()
    assert roles == []


def test_real_dataset_survives_the_round_trip(session):
    dataset = load_karachi_dataset()
    assert import_dataset(session, dataset) is True

    version = session.scalars(select(DatasetVersion)).one()
    assert version.sha256 == dataset.report.sha256
    assert version.source_file == "karachi_local_buses.csv"
    assert version.imported_at is not None
    assert (version.row_count, version.route_count, version.stop_count) == (1279, 52, 563)

    rows = load_rows(session, version.sha256)
    assert rows == dataset.rows
    assert build_catalogue(rows) == build_catalogue(dataset.rows)
    assert session.scalar(select(func.count()).select_from(StopRecord)) == 563

    assert import_dataset(session, dataset) is False
    assert session.scalar(select(func.count()).select_from(RouteStop)) == 1279


def test_new_version_keeps_the_old_one_and_stop_ids(fake_session):
    session = fake_session
    first = load_csv(FIXTURE)
    ids = dict(session.execute(select(StopRecord.name, StopRecord.id)).all())

    second = Dataset(first.rows[:3], replace(first.report, sha256="another version"))
    import_dataset(session, second)
    assert load_rows(session, first.report.sha256) == first.rows
    assert load_rows(session, "another version") == first.rows[:3]
    assert dict(session.execute(select(StopRecord.name, StopRecord.id)).all()) == ids


def test_altered_stored_data_is_detected(fake_session):
    session = fake_session
    dataset = load_csv(FIXTURE)
    session.execute(update(StopRecord).where(StopRecord.name == "Dummyabad").values(name="Other"))
    with pytest.raises(StoredDataError, match="do not match"):
        import_dataset(session, dataset)


def test_unknown_version_is_an_error(session):
    with pytest.raises(StoredDataError, match="not been imported"):
        load_rows(session, "unknown")


@pytest.mark.parametrize(
    "change",
    [
        {"stop_sequence": 0},
        {"stop_sequence": 1},
        {"coord_status": "verified"},
        {"coord_status": "missing"},
        {"latitude": None},
    ],
)
def test_database_rejects_invalid_rows(fake_session, change):
    with pytest.raises(IntegrityError):
        fake_session.execute(update(RouteStop).where(RouteStop.source_line == 3).values(change))


def test_aliases_are_stored_with_their_review(fake_session):
    session = fake_session
    pending = Alias("Dumyabad", "Dummyabad", AliasStatus.PENDING, "test")
    approved = Alias(
        "Kahin Nahi", "Nowhere Chowk", AliasStatus.APPROVED, "test", "R1", date(2026, 1, 2), "ok"
    )
    replace_aliases(session, [pending, approved])
    assert stored_aliases(session) == (pending, approved)
    replace_aliases(session, [approved])
    assert stored_aliases(session) == (approved,)
    replace_aliases(session, [])
    assert stored_aliases(session) == ()


@pytest.mark.parametrize("change", [{"status": "approved"}, {"status": "maybe"}])
def test_database_rejects_unreviewed_approval(fake_session, change):
    replace_aliases(fake_session, [Alias("Dumyabad", "Dummyabad", AliasStatus.PENDING, "test")])
    with pytest.raises(IntegrityError):
        fake_session.execute(update(StopAlias).values(change))
