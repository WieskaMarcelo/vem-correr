"""Auditoria em PostgreSQL (RF-15)."""

from sqlalchemy import Connection, insert

from vem_correr.modules.identity.domain.audit import AuditEvent
from vem_correr.modules.identity.infrastructure.tables import audit_events


class SqlAlchemyAuditLog:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def record(self, event: AuditEvent) -> None:
        self._conn.execute(
            insert(audit_events).values(
                id=event.id,
                action=event.action.value,
                occurred_at=event.occurred_at,
                user_id=event.user_id,
                organization_id=event.organization_id,
                ip=event.ip,
            )
        )
