"""Convite para uma organização (RF-08; CA-09, CA-10).

O convite vale 7 dias, é de uso único, pode ser cancelado e fica preso ao e-mail
convidado: só aceita quem entrou com essa conta (regra aceita em 2026-12-18).
Como nos outros links, guardamos só o hash do token (RNF-02).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import UUID, uuid4

from vem_correr.modules.identity.domain.errors import (
    ActionNotAllowedError,
    ExpiredInvitationError,
    InvalidInvitationTokenError,
)
from vem_correr.modules.identity.domain.organization import Membership, Role
from vem_correr.modules.identity.domain.value_objects import EmailAddress

INVITATION_TTL = timedelta(days=7)


class InvitationStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    CANCELLED = "cancelled"


def ensure_can_manage_invitation(actor_role: Role, invited_role: Role) -> None:
    """RF-10: Owner convida e cancela qualquer papel; Coach, só atletas; Athlete, nada."""
    if actor_role is Role.OWNER:
        return
    if actor_role is Role.COACH and invited_role is Role.ATHLETE:
        return
    raise ActionNotAllowedError()


def visible_roles(actor_role: Role) -> frozenset[Role]:
    """Quais convites cada papel vê (RF-10: Coach vê só os de atletas)."""
    if actor_role is Role.OWNER:
        return frozenset(Role)
    if actor_role is Role.COACH:
        return frozenset({Role.ATHLETE})
    raise ActionNotAllowedError()


@dataclass(eq=False, slots=True)
class Invitation:
    id: UUID
    organization_id: UUID
    email: EmailAddress
    role: Role
    token_hash: str
    invited_by: UUID
    created_at: datetime
    expires_at: datetime
    status: InvitationStatus
    accepted_by: UUID | None = None
    finished_at: datetime | None = None

    @classmethod
    def issue(
        cls,
        *,
        organization_id: UUID,
        email: EmailAddress,
        role: Role,
        token_hash: str,
        invited_by: UUID,
        now: datetime,
    ) -> "Invitation":
        return cls(
            id=uuid4(),
            organization_id=organization_id,
            email=email,
            role=role,
            token_hash=token_hash,
            invited_by=invited_by,
            created_at=now,
            expires_at=now + INVITATION_TTL,
            status=InvitationStatus.PENDING,
        )

    @property
    def is_pending(self) -> bool:
        return self.status is InvitationStatus.PENDING

    def is_expired(self, now: datetime) -> bool:
        return now >= self.expires_at

    def accept(self, *, user_id: UUID, email: EmailAddress, now: datetime) -> Membership:
        if not self.is_pending or email != self.email:
            raise InvalidInvitationTokenError()
        if self.is_expired(now):
            raise ExpiredInvitationError()  # CA-09
        self.status = InvitationStatus.ACCEPTED
        self.accepted_by = user_id
        self.finished_at = now
        return Membership(
            id=uuid4(),
            organization_id=self.organization_id,
            user_id=user_id,
            role=self.role,
            created_at=now,
        )

    def cancel(self, now: datetime) -> None:
        self.status = InvitationStatus.CANCELLED
        self.finished_at = now
