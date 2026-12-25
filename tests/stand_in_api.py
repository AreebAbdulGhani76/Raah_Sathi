"""The real API on the real CSV, with a made-up reviewer login.

Only for browser tests and for trying the website without the main database:
    python -m uvicorn tests.stand_in_api:app --port 8100

Reports are kept in memory. With E2E_DATABASE=1 they go to the Supabase test project instead,
which is emptied first.
"""

import os
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy.orm import sessionmaker

from raah_sathi.api import create_app
from raah_sathi.api.auth import Login
from raah_sathi.api.limits import RateLimiter
from raah_sathi.api.services import build_services
from raah_sathi.data import load_karachi_dataset
from raah_sathi.db.config import make_engine
from raah_sathi.db.datasets import import_dataset
from raah_sathi.db.tables import Base
from raah_sathi.feedback import (
    CorrectionView,
    DecisionView,
    FeedbackStore,
    ReportClosedError,
    ReportNotFoundError,
    ReportView,
)
from raah_sathi.models import ReportStatus
from raah_sathi.verification import ReportEvidence
from tests.supabase_project import safe_test_url

# Made-up accounts that exist only in this file.
REVIEWER, OTHER = "reviewer@example.test", "other@example.test"
PASSWORD = "stand-in-only"
USERS = {REVIEWER: uuid4(), OTHER: uuid4()}


class MemoryAuth:
    def __init__(self):
        self._tokens = {}

    def login(self, email, password):
        if email not in USERS or password != PASSWORD:
            return None
        token = uuid4().hex
        self._tokens[token] = USERS[email]
        return Login(USERS[email], token, 3600)

    def logout(self, token):
        self._tokens.pop(token, None)

    def user_id(self, token) -> UUID | None:
        return self._tokens.get(token)


class MemoryStore:
    def __init__(self, dataset_version):
        self._version = dataset_version
        self._reports: dict[UUID, ReportView] = {}

    def ping(self):
        pass

    def is_reviewer(self, user_id):
        return user_id == USERS[REVIEWER]

    def submit(self, report):
        view = ReportView(
            id=uuid4(),
            dataset_version=self._version,
            status=ReportStatus.PENDING,
            created_at=datetime.now(UTC),
            **vars(report),
        )
        self._reports[view.id] = view
        return view.id

    def evidence(self, route_ids, stop_names):
        return tuple(
            ReportEvidence(r.issue_type, r.status, r.route_id, r.stop_name)
            for r in self._reports.values()
            if r.route_id in route_ids or r.stop_name in stop_names
        )

    def reports(self, *, limit, offset, **filters):
        found = [
            report
            for report in self._reports.values()
            if all(v is None or getattr(report, name) == v for name, v in filters.items())
        ]
        return found[offset : offset + limit], len(found)

    def report(self, report_id):
        if report_id not in self._reports:
            raise ReportNotFoundError
        return self._reports[report_id]

    def decide(self, report_id, decision, note, reviewer_id, original_value, corrected_value):
        view = self.report(report_id)
        if view.status in (ReportStatus.ACCEPTED, ReportStatus.REJECTED):
            raise ReportClosedError
        correction = (
            CorrectionView(original_value, corrected_value)
            if decision is ReportStatus.ACCEPTED
            else None
        )
        made = DecisionView(decision, note, reviewer_id, datetime.now(UTC), correction)
        changed = {"status": decision, "decisions": (*view.decisions, made)}
        self._reports[report_id] = ReportView(**{**vars(view), **changed})
        return self._reports[report_id]


def fresh_store(dataset) -> FeedbackStore:
    sessions = sessionmaker(make_engine(safe_test_url()))
    with sessions.begin() as session:
        for table in reversed(Base.metadata.sorted_tables):
            session.execute(table.delete())
        import_dataset(session, dataset)
    store = FeedbackStore(sessions, dataset.report.sha256)
    store.set_reviewer(USERS[REVIEWER], True)
    return store


_dataset = load_karachi_dataset()
_store = (
    fresh_store(_dataset)
    if os.environ.get("E2E_DATABASE") == "1"
    else MemoryStore(_dataset.report.sha256)
)
app = create_app(
    replace(
        build_services(_dataset, store=_store, auth=MemoryAuth()),
        # Browser tests send many reports and logins from one address.
        feedback_limit=RateLimiter(1000, 600, total=1000),
        login_limit=RateLimiter(1000, 600, total=1000),
    )
)
