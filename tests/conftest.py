import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from raah_sathi.data import load_karachi_dataset
from raah_sathi.db.config import make_engine
from raah_sathi.db.tables import SCHEMA
from raah_sathi.models import SourceRow
from raah_sathi.routing import build_network
from tests.supabase_project import safe_test_url


@pytest.fixture
def network():
    """Builds a network from text: network(R1="A B C", R2="C D")."""

    def build(**routes):
        rows = []
        for route_id, names in routes.items():
            for number, name in enumerate(names.split(), start=1):
                line = len(rows) + 2
                rows.append(
                    SourceRow(line, route_id, "Mini Bus", number, name, None, None, "missing")
                )
        return build_network(rows)

    return build


@pytest.fixture(scope="session")
def real():
    """The supplied dataset and its network."""
    dataset = load_karachi_dataset()
    return dataset, build_network(dataset.rows)


@pytest.fixture(scope="session")
def migrated():
    """An Alembic config and engine for the test project with fresh, empty tables.

    Set TEST_TABLES_READY=1 to reuse the tables of an earlier run, so that the two database
    test files can run at the same time.
    """
    url = safe_test_url()
    config = Config(Path(__file__).parents[1] / "alembic.ini")
    config.attributes["url"] = url
    engine = make_engine(url)
    if os.environ.get("TEST_TABLES_READY") != "1":
        command.upgrade(config, "head")
        command.downgrade(config, "base")
        config.attributes["left_after_downgrade"] = inspect(engine).get_table_names(schema=SCHEMA)
        command.upgrade(config, "head")
    yield config, engine
    engine.dispose()
