"""Organização e vínculo (RF-06).

A organização é o tenant (ADR-0002). O vínculo (Membership) liga um usuário, que
fica fora dos tenants, a uma organização com um papel. A regra central é que toda
organização tem sempre pelo menos um Owner (CA-08).
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

from vem_correr.modules.identity.domain.errors import (
    InvalidOrganizationNameError,
    LastOwnerError,
)

_MIN_NAME_LENGTH = 2
_MAX_NAME_LENGTH = 120


class Role(StrEnum):
    """Papéis do MVP (Fase 0): sem Admin dentro da organização."""

    OWNER = "owner"
    COACH = "coach"
    ATHLETE = "athlete"


@dataclass(frozen=True, slots=True)
class OrganizationName:
    value: str

    @classmethod
    def parse(cls, raw: str) -> "OrganizationName":
        # Espaços repetidos viram um só: "Assessoria   X" e "Assessoria X" são o mesmo nome.
        collapsed = " ".join(raw.split())
        if not _MIN_NAME_LENGTH <= len(collapsed) <= _MAX_NAME_LENGTH:
            raise InvalidOrganizationNameError()
        return cls(collapsed)


@dataclass(frozen=True, slots=True)
class Membership:
    organization_id: UUID
    user_id: UUID
    role: Role
    created_at: datetime


@dataclass(frozen=True, slots=True)
class Organization:
    name: OrganizationName
    created_at: datetime
    id: UUID = field(default_factory=uuid4)

    @classmethod
    def found(
        cls, *, name: str, founder_id: UUID, now: datetime
    ) -> "tuple[Organization, Membership]":
        """Cria a organização com quem a criou como único Owner (RF-06, CA-07)."""
        organization = cls(name=OrganizationName.parse(name), created_at=now)
        owner = Membership(
            organization_id=organization.id, user_id=founder_id, role=Role.OWNER, created_at=now
        )
        return organization, owner


def ensure_an_owner_remains(
    memberships: Iterable[Membership], *, user_id: UUID, new_role: Role | None
) -> None:
    """Recusa mudar o papel de alguém (ou removê-lo, com new_role=None) se a
    organização ficaria sem Owner (CA-08). Usada pelos casos de uso do RF-09."""
    remaining_owners = [m for m in memberships if m.role is Role.OWNER and m.user_id != user_id]
    if new_role is Role.OWNER or remaining_owners:
        return
    raise LastOwnerError()
