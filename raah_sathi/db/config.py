"""Database connection settings, read from the environment or the uncommitted .env file."""

import os
from pathlib import Path

from sqlalchemy import URL, Engine, create_engine, make_url
from sqlalchemy.exc import ArgumentError

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class ConfigError(RuntimeError):
    """A setting is missing or unusable. Messages never contain the setting's value."""


def read_setting(name: str, env_file: Path = ENV_FILE) -> str | None:
    """Return a setting. Real environment variables win over the .env file."""
    if os.environ.get(name):
        return os.environ[name]
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            key, separator, value = line.partition("=")
            if separator and key.strip() == name:
                return value.strip().strip("\"'") or None
    return None


def database_url(name: str = "DATABASE_URL", env_file: Path = ENV_FILE) -> URL:
    value = read_setting(name, env_file)
    if not value:
        raise ConfigError(f"{name} is not set. See .env.example")
    if "[YOUR-PASSWORD]" in value:
        raise ConfigError(f"{name} still contains [YOUR-PASSWORD]")
    try:
        url = make_url(value)
    except (ArgumentError, ValueError):
        raise ConfigError(f"{name} is not a valid connection string") from None
    if url.drivername not in {"postgres", "postgresql", "postgresql+psycopg"}:
        raise ConfigError(f"{name} must start with postgresql://")
    if url.port == 6543:
        raise ConfigError(f"{name} uses the transaction pooler; use the session pooler (port 5432)")
    if url.host not in LOCAL_HOSTS and "sslmode" not in url.query:
        url = url.update_query_dict({"sslmode": "require"})
    return url.set(drivername="postgresql+psycopg")


def make_engine(url: URL, connect_timeout: int = 10) -> Engine:
    # Supabase's session pooler allows few connections in total, and a host such as Vercel can
    # run several copies of the API. So each copy keeps one and never opens more than three.
    return create_engine(
        url,
        pool_size=1,
        max_overflow=2,
        pool_timeout=5,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": connect_timeout},
    )
