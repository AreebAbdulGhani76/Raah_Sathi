"""Validate the canonical CSV and the alias file, then import both: python -m raah_sathi.db"""

import sys
from collections import Counter

from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from raah_sathi.data import DataError, load_karachi_dataset
from raah_sathi.db.aliases import replace_aliases
from raah_sathi.db.config import ConfigError, database_url, make_engine
from raah_sathi.db.datasets import StoredDataError, import_dataset
from raah_sathi.matching import AliasError, load_aliases
from raah_sathi.stops import build_catalogue


def main() -> int:
    # Some Windows consoles cannot print every character in a stop name.
    sys.stdout.reconfigure(errors="backslashreplace")
    try:
        dataset = load_karachi_dataset()
        aliases = load_aliases(build_catalogue(dataset.rows).stops)
        with Session(make_engine(database_url())) as session, session.begin():
            is_new = import_dataset(session, dataset)
            replace_aliases(session, aliases)
    except (AliasError, ConfigError, DataError, StoredDataError) as error:
        print(error)
        return 1
    except OperationalError:
        print("Cannot use the database. Check DATABASE_URL and that the project is not paused.")
        return 1
    except ProgrammingError:
        print("The database tables are missing or outdated. Run: alembic upgrade head")
        return 1

    print(dataset.report.to_text())
    print(f"Database: {'imported' if is_new else 'already imported'}, rows match the CSV")
    counts = Counter(alias.status.value for alias in aliases)
    print(f"Aliases: {len(aliases)}, approved: {counts['approved']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
