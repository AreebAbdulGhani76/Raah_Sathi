"""Store reviewed aliases and read them back."""

from collections.abc import Collection

from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from raah_sathi.db.tables import StopAlias, StopRecord
from raah_sathi.matching import Alias, AliasStatus


def replace_aliases(session: Session, aliases: Collection[Alias]) -> None:
    """Make the table match the reviewed alias file. The caller commits."""
    stop_ids = dict(session.execute(select(StopRecord.name, StopRecord.id)).all())
    session.execute(delete(StopAlias))
    if aliases:
        session.execute(
            insert(StopAlias),
            [
                {
                    "alias": alias.alias,
                    "stop_id": stop_ids[alias.stop_name],
                    "status": alias.status.value,
                    "source": alias.source,
                    "reviewed_by": alias.reviewed_by,
                    "reviewed_at": alias.reviewed_at,
                    "note": alias.note,
                }
                for alias in aliases
            ],
        )


def stored_aliases(session: Session) -> tuple[Alias, ...]:
    found = session.execute(
        select(
            StopAlias.alias,
            StopRecord.name,
            StopAlias.status,
            StopAlias.source,
            StopAlias.reviewed_by,
            StopAlias.reviewed_at,
            StopAlias.note,
        )
        .join(StopRecord, StopRecord.id == StopAlias.stop_id)
        .order_by(StopAlias.id)
    )
    return tuple(
        Alias(alias, stop_name, AliasStatus(status), *rest)
        for alias, stop_name, status, *rest in found
    )
