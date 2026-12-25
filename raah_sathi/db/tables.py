"""Database tables for imported route data. Alembic migrations create them."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    MetaData,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# A private schema: it must not be added to Supabase's exposed Data API schemas.
SCHEMA = "raah_sathi"


class Base(DeclarativeBase):
    metadata = MetaData(schema=SCHEMA)


class DatasetVersion(Base):
    """One imported version of the canonical CSV, identified by its checksum."""

    __tablename__ = "dataset_versions"
    __table_args__ = (UniqueConstraint("sha256", name="uq_dataset_versions_sha256"),)

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    sha256: Mapped[str]
    source_file: Mapped[str]
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    row_count: Mapped[int]
    route_count: Mapped[int]
    stop_count: Mapped[int]


class StopRecord(Base):
    """A canonical stop. The ID stays the same across dataset versions."""

    __tablename__ = "stops"
    __table_args__ = (UniqueConstraint("name", name="uq_stops_name"),)

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    name: Mapped[str]


class RouteStop(Base):
    """One source row of one dataset version."""

    __tablename__ = "route_stops"
    __table_args__ = (
        UniqueConstraint(
            "dataset_version_id", "route_id", "stop_sequence", name="uq_route_stops_sequence"
        ),
        CheckConstraint("stop_sequence > 0", name="ck_route_stops_sequence"),
        CheckConstraint(
            "coord_status IN ('geocoded_unverified', 'estimated', 'missing')",
            name="ck_route_stops_coord_status",
        ),
        CheckConstraint(
            "(coord_status = 'missing') = (latitude IS NULL)"
            " AND (latitude IS NULL) = (longitude IS NULL)",
            name="ck_route_stops_coordinates",
        ),
    )

    dataset_version_id: Mapped[int] = mapped_column(
        ForeignKey(DatasetVersion.id, name="fk_route_stops_dataset_version"), primary_key=True
    )
    source_line: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    route_id: Mapped[str]
    category: Mapped[str]
    stop_sequence: Mapped[int]
    stop_id: Mapped[int] = mapped_column(ForeignKey(StopRecord.id, name="fk_route_stops_stop"))
    latitude: Mapped[float | None]
    longitude: Mapped[float | None]
    coord_status: Mapped[str]


class StopAlias(Base):
    """Another name for a canonical stop. Only approved aliases are used for matching."""

    __tablename__ = "stop_aliases"
    __table_args__ = (
        UniqueConstraint("alias", "stop_id", name="uq_stop_aliases_alias_stop"),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')", name="ck_stop_aliases_status"
        ),
        CheckConstraint(
            "(status = 'pending') = (reviewed_by IS NULL)"
            " AND (reviewed_by IS NULL) = (reviewed_at IS NULL)",
            name="ck_stop_aliases_review",
        ),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    alias: Mapped[str]
    stop_id: Mapped[int] = mapped_column(ForeignKey(StopRecord.id, name="fk_stop_aliases_stop"))
    status: Mapped[str]
    source: Mapped[str]
    reviewed_by: Mapped[str | None]
    reviewed_at: Mapped[date | None]
    note: Mapped[str | None]


class FeedbackReport(Base):
    """A rider's report. It never changes route data."""

    __tablename__ = "feedback_reports"
    __table_args__ = (
        CheckConstraint(
            "issue_type IN ('incorrect_stop_name', 'incorrect_stop_location',"
            " 'stop_missing_from_route', 'incorrect_stop_order', 'route_outdated', 'other')",
            name="ck_feedback_reports_issue_type",
        ),
        CheckConstraint(
            "status IN ('pending', 'accepted', 'rejected', 'needs_more_information')",
            name="ck_feedback_reports_status",
        ),
        CheckConstraint(
            "route_id IS NOT NULL OR stop_id IS NOT NULL", name="ck_feedback_reports_subject"
        ),
        Index("ix_feedback_reports_status_created_at", "status", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    dataset_version_id: Mapped[int] = mapped_column(
        ForeignKey(DatasetVersion.id, name="fk_feedback_reports_dataset_version")
    )
    issue_type: Mapped[str]
    route_id: Mapped[str | None]
    stop_id: Mapped[int | None] = mapped_column(
        ForeignKey(StopRecord.id, name="fk_feedback_reports_stop")
    )
    description: Mapped[str]
    suggested_correction: Mapped[str | None]
    status: Mapped[str] = mapped_column(server_default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ReportDecision(Base):
    """One reviewer decision. Rows are only added, so together they are the audit trail."""

    __tablename__ = "report_decisions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('accepted', 'rejected', 'needs_more_information')",
            name="ck_report_decisions_status",
        ),
        Index("ix_report_decisions_report_id", "report_id"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    report_id: Mapped[UUID] = mapped_column(
        ForeignKey(FeedbackReport.id, name="fk_report_decisions_report")
    )
    status: Mapped[str]
    note: Mapped[str]
    reviewer_id: Mapped[UUID]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Correction(Base):
    """What an accepted report says is right. Kept apart from the source data."""

    __tablename__ = "corrections"
    __table_args__ = (UniqueConstraint("decision_id", name="uq_corrections_decision"),)

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    decision_id: Mapped[int] = mapped_column(
        ForeignKey(ReportDecision.id, name="fk_corrections_decision")
    )
    original_value: Mapped[str | None]
    corrected_value: Mapped[str | None]


class Reviewer(Base):
    """A Supabase Auth user who may review reports."""

    __tablename__ = "reviewers"

    user_id: Mapped[UUID] = mapped_column(primary_key=True)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
