"""Create tables for rider reports, reviewer decisions and corrections"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

SCHEMA = "raah_sathi"


def _created_at(name: str) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def upgrade() -> None:
    op.create_table(
        "feedback_reports",
        sa.Column("id", sa.Uuid(), server_default=sa.func.gen_random_uuid(), primary_key=True),
        sa.Column(
            "dataset_version_id",
            sa.Integer(),
            sa.ForeignKey(
                f"{SCHEMA}.dataset_versions.id", name="fk_feedback_reports_dataset_version"
            ),
            nullable=False,
        ),
        sa.Column("issue_type", sa.String(), nullable=False),
        sa.Column("route_id", sa.String()),
        sa.Column(
            "stop_id",
            sa.Integer(),
            sa.ForeignKey(f"{SCHEMA}.stops.id", name="fk_feedback_reports_stop"),
        ),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("suggested_correction", sa.String()),
        sa.Column("status", sa.String(), server_default="pending", nullable=False),
        _created_at("created_at"),
        sa.CheckConstraint(
            "issue_type IN ('incorrect_stop_name', 'incorrect_stop_location',"
            " 'stop_missing_from_route', 'incorrect_stop_order', 'route_outdated', 'other')",
            name="ck_feedback_reports_issue_type",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'accepted', 'rejected', 'needs_more_information')",
            name="ck_feedback_reports_status",
        ),
        sa.CheckConstraint(
            "route_id IS NOT NULL OR stop_id IS NOT NULL", name="ck_feedback_reports_subject"
        ),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_feedback_reports_status_created_at",
        "feedback_reports",
        ["status", "created_at"],
        schema=SCHEMA,
    )
    op.create_table(
        "report_decisions",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column(
            "report_id",
            sa.Uuid(),
            sa.ForeignKey(f"{SCHEMA}.feedback_reports.id", name="fk_report_decisions_report"),
            nullable=False,
        ),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("note", sa.String(), nullable=False),
        sa.Column("reviewer_id", sa.Uuid(), nullable=False),
        _created_at("created_at"),
        sa.CheckConstraint(
            "status IN ('accepted', 'rejected', 'needs_more_information')",
            name="ck_report_decisions_status",
        ),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_report_decisions_report_id", "report_decisions", ["report_id"], schema=SCHEMA
    )
    op.create_table(
        "corrections",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column(
            "decision_id",
            sa.Integer(),
            sa.ForeignKey(f"{SCHEMA}.report_decisions.id", name="fk_corrections_decision"),
            nullable=False,
        ),
        sa.Column("original_value", sa.String()),
        sa.Column("corrected_value", sa.String()),
        sa.UniqueConstraint("decision_id", name="uq_corrections_decision"),
        schema=SCHEMA,
    )
    op.create_table(
        "reviewers",
        sa.Column("user_id", sa.Uuid(), primary_key=True),
        _created_at("added_at"),
        schema=SCHEMA,
    )
    for table in ("feedback_reports", "report_decisions", "corrections", "reviewers"):
        op.execute(f"ALTER TABLE {SCHEMA}.{table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    for table in ("reviewers", "corrections", "report_decisions", "feedback_reports"):
        op.drop_table(table, schema=SCHEMA)
