"""Reviewer login. Supabase Auth says who a token belongs to; our own table says who may review."""

from dataclasses import dataclass, field
from uuid import UUID

import httpx

from raah_sathi.db.config import ConfigError, read_setting


class AuthUnavailableError(RuntimeError):
    """The login service could not answer."""


@dataclass(frozen=True)
class Login:
    user_id: UUID
    token: str = field(repr=False)
    expires_in: int  # seconds


class SupabaseAuth:
    def __init__(
        self, url: str, publishable_key: str, transport: httpx.BaseTransport | None = None
    ):
        self._client = httpx.Client(
            base_url=url, headers={"apikey": publishable_key}, timeout=5, transport=transport
        )

    def user_id(self, token: str) -> UUID | None:
        """The user a login token belongs to, or None if the token is not valid."""
        if not token.isascii():
            return None
        try:
            response = self._client.get(
                "/auth/v1/user", headers={"Authorization": f"Bearer {token}"}
            )
            if response.status_code in (401, 403):
                return None
            response.raise_for_status()
            return UUID(response.json()["id"])
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
            raise AuthUnavailableError from error

    def login(self, email: str, password: str) -> Login | None:
        """Log in with a password. None means the email or password was not accepted."""
        try:
            response = self._client.post(
                "/auth/v1/token",
                params={"grant_type": "password"},
                json={"email": email, "password": password},
            )
            if response.status_code in (400, 401, 403, 422):
                return None
            response.raise_for_status()
            found = response.json()
            return Login(
                UUID(found["user"]["id"]), str(found["access_token"]), int(found["expires_in"])
            )
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
            raise AuthUnavailableError from error

    def logout(self, token: str) -> None:
        """End this login at Supabase too. A failure is ignored: the token expires anyway."""
        try:
            self._client.post(
                "/auth/v1/logout",
                params={"scope": "local"},
                headers={"Authorization": f"Bearer {token}"},
            )
        except (httpx.HTTPError, ValueError):
            pass


def auth_from_settings() -> SupabaseAuth | None:
    url, key = read_setting("SUPABASE_URL"), read_setting("SUPABASE_PUBLISHABLE_KEY")
    if not url or not key:
        return None
    if not url.startswith("https://"):
        raise ConfigError("SUPABASE_URL must start with https://")
    if key.startswith("sb_secret_"):
        raise ConfigError("SUPABASE_PUBLISHABLE_KEY holds a secret key; use the publishable key")
    return SupabaseAuth(url.rstrip("/"), key)
