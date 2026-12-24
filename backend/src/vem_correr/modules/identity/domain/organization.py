"""Organização (o tenant) e vínculo com papel (RF-06, RF-07; ADR-0002).

O usuário não pertence a nenhum tenant; o vínculo (membership) é que liga uma pessoa
a uma organização com um papel. É nele que isolamento e permissões se encontram.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

from vem_correr.modules.identity.domain.errors import (
    ActionNotAllowedError,
    InvalidOrganizationNameError,
    LastOwnerError,
)
from vem_correr.modules.identity.domain.value_objects import EmailAddress, PersonName

_MIN_NAME_LENGTH = 2
_MAX_NAME_LENGTH = 120


class Role(StrEnum):
    """Papéis do MVP. Um papel Admin fica fora (especificação da Fase 0)."""

    OWNER = "owner"
    COACH = "coach"
    ATHLETE = "athlete"


class OrganizationStatus(StrEnum):
    ACTIVE = "active"
    # SUSPENDED entra com o RF-16 (administração da plataforma).


@dataclass(frozen=True, slots=True)
class OrganizationName:
    value: str

    @classmethod
    def parse(cls, raw: str) -> "OrganizationName":
        trimmed = raw.strip()
        if not _MIN_NAME_LENGTH <= len(trimmed) <= _MAX_NAME_LENGTH:
            raise InvalidOrganizationNameError()
        return cls(trimmed)


@dataclass(frozen=True, slots=True)
class Membership:
    id: UUID
    organization_id: UUID
    user_id: UUID
    role: Role
    created_at: datetime


@dataclass(eq=False, slots=True)
class Organization:
    id: UUID
    name: OrganizationName
    status: OrganizationStatus
    created_at: datetime

    @classmethod
    def found(
        cls, *, name: OrganizationName, founder_id: UUID, now: datetime
    ) -> tuple["Organization", Membership]:
        """Cria a organização e o vínculo de Owner de quem a criou (CA-07).

        Os dois nascem juntos: toda organização tem sempre pelo menos um Owner (RF-06).
        """
        organization = cls(id=uuid4(), name=name, status=OrganizationStatus.ACTIVE, created_at=now)
        owner = Membership(
            id=uuid4(),
            organization_id=organization.id,
            user_id=founder_id,
            role=Role.OWNER,
            created_at=now,
        )
        return organization, owner


@dataclass(frozen=True, slots=True)
class MyOrganization:
    """Uma organização vista por um membro: os dados dela e o papel dele."""

    organization: Organization
    role: Role


@dataclass(frozen=True, slots=True)
class Member:
    """Uma pessoa vista na lista de membros (RF-10): vínculo, nome e e-mail."""

    membership_id: UUID
    user_id: UUID
    name: PersonName
    email: EmailAddress
    role: Role
    since: datetime


def ensure_can_manage_members(actor_role: Role) -> None:
    """RF-09/RF-10: só o Owner remove pessoas ou muda papéis (negação por padrão)."""
    if actor_role is not Role.OWNER:
        raise ActionNotAllowedError()


def ensure_can_view_audit(actor_role: Role) -> None:
    """RF-10, "ver log de auditoria da organização": só o Owner."""
    if actor_role is not Role.OWNER:
        raise ActionNotAllowedError()


def visible_member_roles(actor_role: Role) -> frozenset[Role]:
    """RF-10, "ver lista de membros": Owner vê todos; Coach, só atletas; Athlete, ninguém."""
    if actor_role is Role.OWNER:
        return frozenset(Role)
    if actor_role is Role.COACH:
        return frozenset({Role.ATHLETE})
    raise ActionNotAllowedError()


def ensure_an_owner_remains(*, owners: int, losing_owner: bool) -> None:
    """CA-08: a operação não pode deixar a organização sem nenhum Owner."""
    if losing_owner and owners <= 1:
        raise LastOwnerError()
