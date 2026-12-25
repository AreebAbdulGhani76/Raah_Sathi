import logging

from alembic import context

from raah_sathi.db.config import database_url, make_engine
from raah_sathi.db.tables import SCHEMA, Base

logging.basicConfig(format="%(message)s")
logging.getLogger("alembic").setLevel(logging.INFO)


def include_name(name, type_, parent_names):
    return name == SCHEMA if type_ == "schema" else True


def run(**options) -> None:
    context.configure(
        target_metadata=Base.metadata,
        include_schemas=True,
        include_name=include_name,
        version_table_schema=SCHEMA,
        **options,
    )
    with context.begin_transaction():
        # Alembic's own version table lives in this schema, so it must exist first.
        context.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
        context.run_migrations()


if context.is_offline_mode():
    run(dialect_name="postgresql", literal_binds=True)
else:
    engine = make_engine(context.config.attributes.get("url") or database_url())
    with engine.connect() as connection:
        run(connection=connection)
    engine.dispose()
