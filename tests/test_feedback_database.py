"""The API and feedback store against the Supabase test project."""

from dataclasses import replace
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from raah_sathi.api import create_app
from raah_sathi.api.services import build_services
from raah_sathi.data import Dataset, load_csv
from raah_sathi.db.config import read_setting
from raah_sathi.db.datasets import import_dataset, load_rows
from raah_sathi.db.tables import Correction, DatasetVersion, FeedbackReport, ReportDecision
from raah_sathi.feedback import FeedbackStore

FIXTURE = Path(__file__).parent / "fixtures" / "fake_routes.csv"

pytestmark = pytest.mark.skipif(
    not read_setting("TEST_DATABASE_URL"), reason="TEST_DATABASE_URL is not set"
)


def fake_dataset():
    """The fake routes under names test_database.py does not use, so both can run at once."""
    dataset = load_csv(FIXTURE)
    rows = tuple(replace(row, stop_name=f"{row.stop_name} B") for row in dataset.rows)
    return Dataset(rows, replace(dataset.report, sha256="feedback tests"))


@pytest.fixture(scope="module")
def imported(migrated):
    """One open transaction holding the fake routes, shared to save slow network round trips."""
    with migrated[1].connect() as connection:
        connection.begin()  # without this, the commit below would be a real one
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            import_dataset(session, fake_dataset())
            session.commit()
        yield connection


REVIEWER = uuid4()
OUTDATED = {"issue_type": "route_outdated", "route_id": "FAKE-1", "description": "Band hai"}
RENAME = {
    "issue_type": "incorrect_stop_name",
    "stop_name": "Dummyabad B",
    "description": "Naam ghalat hai",
    "suggested_correction": "Dumyabad",
}


class AnyoneIsTheReviewer:
    def user_id(self, token):
        return REVIEWER


@pytest.fixture
def api(imported):
    """The real API and store on the fake routes, with one reviewer. Rolled back after."""
    changes = imported.begin_nested()
    dataset = fake_dataset()
    sessions = sessionmaker(imported, join_transaction_mode="create_savepoint")
    store = FeedbackStore(sessions, dataset.report.sha256)
    store.set_reviewer(REVIEWER, True)
    client = TestClient(create_app(build_services(dataset, (), store, AnyoneIsTheReviewer())))
    client.headers["Authorization"] = "Bearer token"
    client.store = store
    yield client
    changes.rollback()


def submit(api, body):
    response = api.post("/api/feedback", json=body)
    assert response.status_code == 201, response.text
    return response.json()["feedback_id"]


def decide(api, report_id, status, **more):
    body = {"status": status, "note": "Dekh liya", **more}
    return api.patch(f"/api/admin/feedback/{report_id}", json=body)


def test_review_leaves_a_trail_and_never_changes_routes(api, imported):
    report_id = submit(api, RENAME)
    details = api.get(f"/api/admin/feedback/{report_id}").json()
    assert (details["status"], details["decisions"]) == ("pending", [])
    assert details["suggested_correction"] == "Dumyabad"
    assert {row["route_id"] for row in details["source_rows"]} == {"FAKE-1", "FAKE-2"}

    assert decide(api, report_id, "needs_more_information").status_code == 200
    decided = decide(api, report_id, "accepted", corrected_value="Dumyabad").json()
    assert decided["status"] == "accepted"
    assert [d["status"] for d in decided["decisions"]] == ["needs_more_information", "accepted"]
    assert {UUID(d["reviewer_id"]) for d in decided["decisions"]} == {REVIEWER}
    assert decided["decisions"][0]["correction"] is None
    assert decided["decisions"][1]["correction"] == {
        "original_value": "Dummyabad B",
        "corrected_value": "Dumyabad",
    }

    assert decide(api, report_id, "rejected").status_code == 409
    with Session(imported, join_transaction_mode="create_savepoint") as session:
        first = fake_dataset()
        assert load_rows(session, first.report.sha256) == first.rows
    assert api.get("/api/stops/details", params={"name": "Dummyabad B"}).status_code == 200


def test_only_accepted_reports_change_a_label(api):
    trip = {"origin_stop": "Testpur 5 B", "destination_stop": "Testpur 5½ B"}

    def verification():
        found = api.post("/api/journeys/search", json=trip).json()
        return found["journeys"][0]["verification"]

    assert verification()["feedback"] == "none"
    report_id = submit(api, OUTDATED)
    assert (verification()["feedback"], verification()["label"]) == ("pending", "Dataset-listed")
    decide(api, report_id, "accepted")
    assert (verification()["feedback"], verification()["label"]) == (
        "accepted",
        "Needs verification",
    )


def test_reports_are_filtered_and_paged(api):
    ids = {submit(api, OUTDATED), submit(api, OUTDATED)}
    renamed = submit(api, RENAME)
    decide(api, renamed, "rejected")

    def listed(**filters):
        page = api.get("/api/admin/feedback", params=filters).json()
        return page["total"], {report["feedback_id"] for report in page["reports"]}

    assert listed() == (3, ids | {renamed})
    assert listed(status="pending", route_id="FAKE-1") == (2, ids)
    assert listed(stop_name="Dummyabad B", issue_type="incorrect_stop_name") == (1, {renamed})
    pages = [listed(status="pending", limit=1, offset=n) for n in (0, 1, 2)]
    assert [total for total, _ in pages] == [2, 2, 2]
    assert pages[0][1] | pages[1][1] == ids and pages[2][1] == set()


def test_unknown_report_and_removed_reviewer(api):
    assert api.get(f"/api/admin/feedback/{uuid4()}").status_code == 404
    assert decide(api, uuid4(), "accepted").status_code == 404
    api.store.set_reviewer(REVIEWER, False)
    assert api.get("/api/admin/feedback").status_code == 403


def test_reports_need_an_imported_dataset(api):
    api.store._dataset_version = "never imported"
    assert api.post("/api/feedback", json=OUTDATED).status_code == 503


@pytest.mark.parametrize(
    "change",
    [{"status": "reviewed"}, {"issue_type": "fare"}, {"route_id": None, "stop_id": None}],
)
def test_database_rejects_invalid_reports(imported, change):
    values = {"issue_type": "other", "route_id": "FAKE-1", "description": "x", **change}
    with Session(imported, join_transaction_mode="create_savepoint") as session:
        version = session.scalars(select(DatasetVersion.id)).first()
        session.add(FeedbackReport(dataset_version_id=version, **values))
        with pytest.raises(IntegrityError):
            session.flush()


def test_reports_with_decisions_cannot_be_deleted(api, imported):
    decide(api, submit(api, RENAME), "accepted")
    for table in (FeedbackReport, ReportDecision):
        with Session(imported, join_transaction_mode="create_savepoint") as session:
            with pytest.raises(IntegrityError):
                session.execute(table.__table__.delete())
            session.rollback()
            assert session.scalar(select(func.count()).select_from(Correction)) == 1
