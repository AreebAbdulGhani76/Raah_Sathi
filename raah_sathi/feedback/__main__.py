"""Allow or stop a reviewer:  python -m raah_sathi.feedback add|remove USER_ID

USER_ID is the user's UID in Supabase (Authentication > Users).
"""

import argparse
import sys
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from raah_sathi.db.config import ConfigError, database_url, make_engine
from raah_sathi.feedback import FeedbackStore


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m raah_sathi.feedback", description=__doc__)
    parser.add_argument("action", choices=["add", "remove"])
    parser.add_argument("user_id", type=UUID)
    arguments = parser.parse_args()
    try:
        store = FeedbackStore(sessionmaker(make_engine(database_url())), "")
        store.set_reviewer(arguments.user_id, arguments.action == "add")
    except ConfigError as error:
        print(error)
        return 1
    except SQLAlchemyError:
        print("Cannot use the database. Check DATABASE_URL and run: alembic upgrade head")
        return 1
    print(f"Reviewer {'added' if arguments.action == 'add' else 'removed'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
