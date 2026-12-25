"""The Supabase test project. Its tables get dropped, so it must never be the main project."""

from sqlalchemy import URL

from raah_sathi.db.config import ConfigError, database_url, read_setting


def safe_test_url() -> URL:
    url = database_url("TEST_DATABASE_URL")
    if read_setting("DATABASE_URL"):
        main = database_url()
        if (url.host, url.username, url.database) == (main.host, main.username, main.database):
            raise ConfigError("TEST_DATABASE_URL points at the main database")
    return url
