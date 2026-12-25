import pytest

from raah_sathi.db.config import ConfigError, database_url

SECRET = "s3cretvalue"


@pytest.fixture
def env_file(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    def write(value):
        path = tmp_path / ".env"
        path.write_text(f"# comment\nOTHER=1\nDATABASE_URL={value}\n", encoding="utf-8")
        return path

    return write


def test_supabase_url_uses_psycopg_and_ssl(env_file):
    value = f"postgresql://postgres.ref:{SECRET}@x.pooler.supabase.com:5432/postgres"
    url = database_url(env_file=env_file(value))
    assert url.drivername == "postgresql+psycopg"
    assert url.password == SECRET
    assert url.query["sslmode"] == "require"


def test_environment_variable_wins(env_file, monkeypatch):
    path = env_file("postgresql://a@localhost/from_file")
    monkeypatch.setenv("DATABASE_URL", "postgresql://a@localhost/from_env")
    assert database_url(env_file=path).database == "from_env"


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("", "not set"),
        ("postgresql://postgres:[YOUR-PASSWORD]@host:5432/postgres", "YOUR-PASSWORD"),
        (f"{SECRET}", "not a valid"),
        (f"postgresql://u:{SECRET}@host:port/db", "not a valid"),
        (f"mysql://u:{SECRET}@host/db", "postgresql://"),
        (f"postgresql://u:{SECRET}@host:6543/db", "session pooler"),
    ],
)
def test_bad_settings_are_explained_without_the_secret(env_file, value, message):
    with pytest.raises(ConfigError, match=message) as caught:
        database_url(env_file=env_file(value))
    assert SECRET not in str(caught.value)
