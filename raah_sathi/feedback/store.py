"""Store rider reports and reviewer decisions. Route data is never changed here."""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session, sessionmaker

from raah_sathi.db.datasets import StoredDataError
from raah_sathi.db.tables import (
    Correction,
    DatasetVersion,
    FeedbackReport,
    ReportDecision,
    Reviewer,
    StopRecord,
)
from raah_sathi.feedback.rules import NewReport
from raah_sathi.models import IssueType, ReportStatus
from raah_sathi.verification import ReportEvidence

CLOSED = {ReportStatus.ACCEPTED, ReportStatus.REJECTED}


class ReportNotFoundError(LookupError):
    pass


class ReportClosedError(RuntimeError):
    """The report already has a final decision."""


@dataclass(frozen=True)
class CorrectionView:
    original_value: str | None
    corrected_value: str | None


@dataclass(frozen=True)
class DecisionView:
    status: ReportStatus
    note: str
    reviewer_id: UUID
    created_at: datetime
    correction: CorrectionView | None


@dataclass(frozen=True)
class ReportView:
    id: UUID
    dataset_version: str
    issue_type: IssueType
    route_id: str | None
    stop_name: str | None
    description: str
    suggested_correction: str | None
    status: ReportStatus
    created_at: datetime
    decisions: tuple[DecisionView, ...] = ()  # oldest first; empty in lists


class FeedbackStore:
    def __init__(self, sessions: sessionmaker[Session], dataset_version: str):
        self._sessions = sessions
        self._dataset_version = dataset_version

    def ping(self) -> None:
        with self._sessions() as session:
            session.execute(text("SELECT 1"))

    def is_reviewer(self, user_id: UUID) -> bool:
        with self._sessions() as session:
            return session.get(Reviewer, user_id) is not None

    def set_reviewer(self, user_id: UUID, allowed: bool) -> None:
        with self._sessions.begin() as session:
            reviewer = session.get(Reviewer, user_id)
            if allowed and reviewer is None:
                session.add(Reviewer(user_id=user_id))
            elif not allowed and reviewer is not None:
                session.delete(reviewer)

    def submit(self, report: NewReport) -> UUID:
        with self._sessions.begin() as session:
            version_id = session.scalar(
                select(DatasetVersion.id).where(DatasetVersion.sha256 == self._dataset_version)
            )
            stop_id = session.scalar(
                select(StopRecord.id).where(StopRecord.name == report.stop_name)
            )
            if version_id is None or (report.stop_name is not None and stop_id is None):
                raise StoredDataError("The current dataset version has not been imported")
            record = FeedbackReport(
                dataset_version_id=version_id,
                issue_type=report.issue_type.value,
                route_id=report.route_id,
                stop_id=stop_id,
                description=report.description,
                suggested_correction=report.suggested_correction,
            )
            session.add(record)
            session.flush()
            return record.id

    def evidence(
        self, route_ids: Collection[str], stop_names: Collection[str]
    ) -> tuple[ReportEvidence, ...]:
        """Reports that may concern these routes or stops."""
        query = (
            select(
                FeedbackReport.issue_type,
                FeedbackReport.status,
                FeedbackReport.route_id,
                StopRecord.name,
            )
            .outerjoin(StopRecord, StopRecord.id == FeedbackReport.stop_id)
            .where(or_(FeedbackReport.route_id.in_(route_ids), StopRecord.name.in_(stop_names)))
        )
        with self._sessions() as session:
            return tuple(
                ReportEvidence(IssueType(issue), ReportStatus(status), route_id, stop_name)
                for issue, status, route_id, stop_name in session.execute(query)
            )

    def reports(
        self,
        *,
        status: ReportStatus | None = None,
        issue_type: IssueType | None = None,
        route_id: str | None = None,
        stop_name: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[ReportView], int]:
        """One page of reports, oldest first, and the total number that fit the filters."""
        query = _report_query()
        for column, value in (
            (FeedbackReport.status, status),
            (FeedbackReport.issue_type, issue_type),
            (FeedbackReport.route_id, route_id),
            (StopRecord.name, stop_name),
        ):
            if value is not None:
                query = query.where(column == value)
        with self._sessions() as session:
            total = session.scalar(select(func.count()).select_from(query.subquery()))
            page = query.order_by(FeedbackReport.created_at, FeedbackReport.id)
            found = session.execute(page.limit(limit).offset(offset))
            return [_view(*row) for row in found], total

    def report(self, report_id: UUID) -> ReportView:
        with self._sessions() as session:
            return _load(session, report_id)

    def decide(
        self,
        report_id: UUID,
        decision: ReportStatus,
        note: str,
        reviewer_id: UUID,
        original_value: str | None = None,
        corrected_value: str | None = None,
    ) -> ReportView:
        """Record a decision. Accepting also records a correction, but applies nothing."""
        if decision is ReportStatus.PENDING:
            raise ValueError("A decision cannot be pending")
        with self._sessions.begin() as session:
            # Locked, so two reviewers cannot both decide.
            record = session.get(FeedbackReport, report_id, with_for_update=True)
            if record is None:
                raise ReportNotFoundError
            if record.status in CLOSED:
                raise ReportClosedError
            record.status = decision.value
            made = ReportDecision(
                report_id=report_id, status=decision.value, note=note, reviewer_id=reviewer_id
            )
            session.add(made)
            session.flush()
            if decision is ReportStatus.ACCEPTED:
                session.add(
                    Correction(
                        decision_id=made.id,
                        original_value=original_value,
                        corrected_value=corrected_value,
                    )
                )
                session.flush()
            return _load(session, report_id)


def _report_query():
    return (
        select(
            FeedbackReport.id,
            DatasetVersion.sha256,
            FeedbackReport.issue_type,
            FeedbackReport.route_id,
            StopRecord.name,
            FeedbackReport.description,
            FeedbackReport.suggested_correction,
            FeedbackReport.status,
            FeedbackReport.created_at,
        )
        .join(DatasetVersion, DatasetVersion.id == FeedbackReport.dataset_version_id)
        .outerjoin(StopRecord, StopRecord.id == FeedbackReport.stop_id)
    )


def _view(report_id, version, issue_type, route_id, stop_name, description, suggested, status, at):
    return ReportView(
        report_id,
        version,
        IssueType(issue_type),
        route_id,
        stop_name,
        description,
        suggested,
        ReportStatus(status),
        at,
    )


def _load(session: Session, report_id: UUID) -> ReportView:
    row = session.execute(_report_query().where(FeedbackReport.id == report_id)).one_or_none()
    if row is None:
        raise ReportNotFoundError
    view = _view(*row)
    found = session.execute(
        select(ReportDecision, Correction)
        .outerjoin(Correction, Correction.decision_id == ReportDecision.id)
        .where(ReportDecision.report_id == report_id)
        .order_by(ReportDecision.id)
    )
    decisions = tuple(
        DecisionView(
            ReportStatus(made.status),
            made.note,
            made.reviewer_id,
            made.created_at,
            correction and CorrectionView(correction.original_value, correction.corrected_value),
        )
        for made, correction in found
    )
    return ReportView(**{**vars(view), "decisions": decisions})
