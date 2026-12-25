"""Create tables for imported route data"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SCHEMA = "raah_sathi"


def upgrade() -> None:
    op.create_table(
        "dataset_versions",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("sha256", sa.String(), nullable=False),
        sa.Column("source_file", sa.String(), nullable=False),
        sa.Column(
            "imported_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("row_count", sa.Integer(), nullable=False),
        sa.Column("route_count", sa.Integer(), nullable=False),
        sa.Column("stop_count", sa.Integer(), nullable=False),
        sa.UniqueConstraint("sha256", name="uq_dataset_versions_sha256"),
        schema=SCHEMA,
    )
    op.create_table(
        "stops",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.UniqueConstraint("name", name="uq_stops_name"),
        schema=SCHEMA,
    )
    op.create_table(
        "route_stops",
        sa.Column(
            "dataset_version_id",
            sa.Integer(),
            sa.ForeignKey(f"{SCHEMA}.dataset_versions.id", name="fk_route_stops_dataset_version"),
            primary_key=True,
        ),
        sa.Column("source_line", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("route_id", sa.String(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("stop_sequence", sa.Integer(), nullable=False),
        sa.Column(
            "stop_id",
            sa.Integer(),
            sa.ForeignKey(f"{SCHEMA}.stops.id", name="fk_route_stops_stop"),
            nullable=False,
        ),
        sa.Column("latitude", sa.Float()),
        sa.Column("longitude", sa.Float()),
        sa.Column("coord_status", sa.String(), nullable=False),
        sa.UniqueConstraint(
            "dataset_version_id", "route_id", "stop_sequence", name="uq_route_stops_sequence"
        ),
        sa.CheckConstraint("stop_sequence > 0", name="ck_route_stops_sequence"),
        sa.CheckConstraint(
            "coord_status IN ('geocoded_unverified', 'estimated', 'missing')",
            name="ck_route_stops_coord_status",
        ),
        sa.CheckConstraint(
            "(coord_status = 'missing') = (latitude IS NULL)"
            " AND (latitude IS NULL) = (longitude IS NULL)",
            name="ck_route_stops_coordinates",
        ),
        schema=SCHEMA,
    )
    # No policies: only the table owner, used by the backend, can read or write.
    for table in ("alembic_version", "dataset_versions", "stops", "route_stops"):
        op.execute(f"ALTER TABLE {SCHEMA}.{table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("route_stops", schema=SCHEMA)
    op.drop_table("stops", schema=SCHEMA)
    op.drop_table("dataset_versions", schema=SCHEMA)
