"""Auditoria em PostgreSQL (RF-15)."""

from datetime import UTC, datetime

from sqlalchemy import Connection, delete, select

from tests.integration.test_user_repository import _usuario
from vem_correr.modules.identity.domain.audit import AuditAction, AuditEvent
from vem_correr.modules.identity.infrastructure.audit_log import SqlAlchemyAuditLog
from vem_correr.modules.identity.infrastructure.tables import audit_events, users
from vem_correr.modules.identity.infrastructure.user_repository import (
    SqlAlchemyUserRepository,
)

AGORA = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def test_evento_sobrevive_a_exclusao_do_usuario(connection: Connection) -> None:
    usuario = _usuario()
    SqlAlchemyUserRepository(connection).add(usuario)
    SqlAlchemyAuditLog(connection).record(
        AuditEvent(AuditAction.LOGIN_SUCCEEDED, AGORA, user_id=usuario.id)
    )
    connection.execute(delete(users).where(users.c.id == usuario.id))

    assert connection.execute(select(audit_events.c.user_id)).scalar_one() == usuario.id


def test_grava_evento_com_quem_o_que_quando_e_origem(connection: Connection) -> None:
    usuario = _usuario()
    SqlAlchemyUserRepository(connection).add(usuario)
    log = SqlAlchemyAuditLog(connection)

    log.record(AuditEvent(AuditAction.LOGIN_FAILED, AGORA, user_id=usuario.id, ip="2001:db8::1"))
    log.record(AuditEvent(AuditAction.LOGIN_FAILED, AGORA))

    linhas = connection.execute(select(audit_events).order_by(audit_events.c.user_id)).all()
    assert [(e.action, e.user_id, e.ip, e.occurred_at) for e in linhas] == [
        ("login_failed", usuario.id, "2001:db8::1", AGORA),
        ("login_failed", None, None, AGORA),
    ]
