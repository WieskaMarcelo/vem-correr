"""Sessões e tentativas de login em PostgreSQL (RF-02, RNF-02, RNF-03)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, delete, insert, select, update

from vem_correr.modules.identity.domain.session import Session
from vem_correr.modules.identity.infrastructure.tables import login_failures, sessions


class SqlAlchemySessionRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def add(self, session: Session) -> None:
        self._conn.execute(
            insert(sessions).values(
                id=session.id,
                user_id=session.user_id,
                token_hash=session.token_hash,
                created_at=session.created_at,
                last_seen_at=session.last_seen_at,
                active_organization_id=session.active_organization_id,
            )
        )

    def get_by_token_hash(self, token_hash: str) -> Session | None:
        row = self._conn.execute(
            select(sessions).where(sessions.c.token_hash == token_hash)
        ).one_or_none()
        if row is None:
            return None
        return Session(
            id=row.id,
            user_id=row.user_id,
            token_hash=row.token_hash,
            created_at=row.created_at,
            last_seen_at=row.last_seen_at,
            active_organization_id=row.active_organization_id,
        )

    def save(self, session: Session) -> None:
        self._conn.execute(
            update(sessions)
            .where(sessions.c.id == session.id)
            .values(
                last_seen_at=session.last_seen_at,
                active_organization_id=session.active_organization_id,
            )
        )

    def delete(self, session: Session) -> None:
        self._conn.execute(delete(sessions).where(sessions.c.id == session.id))

    def delete_all_for_user(self, user_id: UUID) -> None:
        self._conn.execute(delete(sessions).where(sessions.c.user_id == user_id))


class SqlAlchemyLoginAttempts:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def recent_failures(self, account_key: str, since: datetime) -> list[datetime]:
        rows = self._conn.execute(
            select(login_failures.c.failed_at)
            .where(login_failures.c.account_key == account_key)
            .where(login_failures.c.failed_at >= since)
            .order_by(login_failures.c.failed_at)
        ).scalars()
        return list(rows)

    def record_failure(self, account_key: str, at: datetime) -> None:
        self._conn.execute(insert(login_failures).values(account_key=account_key, failed_at=at))

    def clear(self, account_key: str) -> None:
        self._conn.execute(
            delete(login_failures).where(login_failures.c.account_key == account_key)
        )
