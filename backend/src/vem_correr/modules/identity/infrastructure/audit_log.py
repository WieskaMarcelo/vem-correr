"""Auditoria em PostgreSQL (RF-15)."""

from uuid import UUID

from sqlalchemy import Connection, insert, select

from vem_correr.modules.identity.domain.audit import AuditAction, AuditEntry, AuditEvent
from vem_correr.modules.identity.infrastructure.tables import audit_events, users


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

    def recent(self, organization_id: UUID, *, limit: int) -> list[AuditEntry]:
        # O filtro repete o que o RLS já garante: defesa em profundidade (ADR-0006).
        rows = self._conn.execute(
            select(
                audit_events.c.id,
                audit_events.c.action,
                audit_events.c.occurred_at,
                users.c.name,
            )
            .select_from(audit_events.outerjoin(users, users.c.id == audit_events.c.user_id))
            .where(audit_events.c.organization_id == organization_id)
            .order_by(audit_events.c.occurred_at.desc(), audit_events.c.id)
            .limit(limit)
        ).all()
        return [
            AuditEntry(row.id, AuditAction(row.action), row.occurred_at, row.name) for row in rows
        ]
