"""Create the table for reviewed stop aliases"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

SCHEMA = "raah_sathi"


def upgrade() -> None:
    op.create_table(
        "stop_aliases",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("alias", sa.String(), nullable=False),
        sa.Column(
            "stop_id",
            sa.Integer(),
            sa.ForeignKey(f"{SCHEMA}.stops.id", name="fk_stop_aliases_stop"),
            nullable=False,
        ),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("reviewed_by", sa.String()),
        sa.Column("reviewed_at", sa.Date()),
        sa.Column("note", sa.String()),
        sa.UniqueConstraint("alias", "stop_id", name="uq_stop_aliases_alias_stop"),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')", name="ck_stop_aliases_status"
        ),
        sa.CheckConstraint(
            "(status = 'pending') = (reviewed_by IS NULL)"
            " AND (reviewed_by IS NULL) = (reviewed_at IS NULL)",
            name="ck_stop_aliases_review",
        ),
        schema=SCHEMA,
    )
    op.execute(f"ALTER TABLE {SCHEMA}.stop_aliases ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("stop_aliases", schema=SCHEMA)
