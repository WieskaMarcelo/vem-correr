"""Contagem de pedidos por IP em PostgreSQL (RNF-03).

No banco, e não na memória do processo, para que o limite valha com mais de um
servidor da API rodando ao mesmo tempo.
"""

from datetime import datetime

from sqlalchemy import Connection, delete, insert, select

from vem_correr.modules.identity.infrastructure.tables import rate_limit_hits as hits


class SqlAlchemyRequestLog:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def recent(self, bucket: str, key: str, since: datetime) -> list[datetime]:
        rows = self._conn.execute(
            select(hits.c.hit_at)
            .where(hits.c.bucket == bucket, hits.c.client_key == key, hits.c.hit_at > since)
            .order_by(hits.c.hit_at)
        ).scalars()
        return list(rows)

    def add(self, bucket: str, key: str, at: datetime, *, prune_before: datetime) -> None:
        self._conn.execute(
            delete(hits).where(
                hits.c.bucket == bucket, hits.c.client_key == key, hits.c.hit_at <= prune_before
            )
        )
        self._conn.execute(insert(hits).values(bucket=bucket, client_key=key, hit_at=at))
