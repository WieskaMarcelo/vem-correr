"""Evento de auditoria (RF-15).

Responde quem (user_id), o quê (action), quando (occurred_at), em qual organização
(organization_id, a partir do RF-06) e de onde (ip). Por minimização de dados, não
guarda e-mail digitado, senha, token nem hash (RNF-05).
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4


class AuditAction(StrEnum):
    LOGIN_SUCCEEDED = "login_succeeded"
    LOGIN_FAILED = "login_failed"
    LOGIN_BLOCKED = "login_blocked"
    RECOVERY_REQUESTED = "password_reset_requested"
    RECOVERY_COMPLETED = "password_reset_completed"
    ORGANIZATION_CREATED = "organization_created"
    INVITATION_CREATED = "invitation_created"
    INVITATION_ACCEPTED = "invitation_accepted"
    INVITATION_CANCELLED = "invitation_cancelled"
    MEMBER_ROLE_CHANGED = "member_role_changed"
    MEMBER_REMOVED = "member_removed"
    MEMBER_LEFT = "member_left"


@dataclass(frozen=True, slots=True)
class AuditEvent:
    action: AuditAction
    occurred_at: datetime
    user_id: UUID | None = None
    ip: str | None = None
    organization_id: UUID | None = None
    id: UUID = field(default_factory=uuid4)


@dataclass(frozen=True, slots=True)
class AuditEntry:
    """Linha do log de auditoria da organização, como o Owner vê (RF-10, RF-15).

    Mostra quem, o quê e quando. O IP fica fora da tela por minimização de dados: a
    origem continua gravada para investigação, mas não é exposta a outros membros.
    actor_name é None quando o evento não tem autor ou a conta já foi excluída.
    """

    id: UUID
    action: AuditAction
    occurred_at: datetime
    actor_name: str | None
