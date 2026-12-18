"""Convites em PostgreSQL, com RLS (RF-08, ADR-0006)."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Connection, insert, select, update

from vem_correr.modules.identity.domain.invitation import Invitation, InvitationStatus
from vem_correr.modules.identity.domain.organization import Role
from vem_correr.modules.identity.domain.value_objects import EmailAddress
from vem_correr.modules.identity.infrastructure.tables import invitations


def _to_invitation(row: Any) -> Invitation:
    return Invitation(
        id=row.id,
        organization_id=row.organization_id,
        email=EmailAddress(row.email),
        role=Role(row.role),
        token_hash=row.token_hash,
        invited_by=row.invited_by,
        created_at=row.created_at,
        expires_at=row.expires_at,
        status=InvitationStatus(row.status),
        accepted_by=row.accepted_by,
        finished_at=row.finished_at,
    )


class SqlAlchemyInvitationRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def add(self, invitation: Invitation) -> None:
        self._conn.execute(
            insert(invitations).values(
                id=invitation.id,
                organization_id=invitation.organization_id,
                email=invitation.email.value,
                role=invitation.role.value,
                token_hash=invitation.token_hash,
                invited_by=invitation.invited_by,
                created_at=invitation.created_at,
                expires_at=invitation.expires_at,
                status=invitation.status.value,
                accepted_by=invitation.accepted_by,
                finished_at=invitation.finished_at,
            )
        )

    def save(self, invitation: Invitation) -> None:
        self._conn.execute(
            update(invitations)
            .where(invitations.c.id == invitation.id)
            .values(
                status=invitation.status.value,
                accepted_by=invitation.accepted_by,
                finished_at=invitation.finished_at,
            )
        )

    def get(self, organization_id: UUID, invitation_id: UUID) -> Invitation | None:
        row = self._conn.execute(
            select(invitations)
            .where(invitations.c.organization_id == organization_id)
            .where(invitations.c.id == invitation_id)
        ).one_or_none()
        return _to_invitation(row) if row else None

    def get_by_token_hash(self, token_hash: str) -> Invitation | None:
        row = self._conn.execute(
            select(invitations).where(invitations.c.token_hash == token_hash)
        ).one_or_none()
        return _to_invitation(row) if row else None

    def pending_for_email(self, organization_id: UUID, email: EmailAddress) -> Invitation | None:
        row = self._conn.execute(
            select(invitations)
            .where(invitations.c.organization_id == organization_id)
            .where(invitations.c.email == email.value)
            .where(invitations.c.status == InvitationStatus.PENDING.value)
        ).one_or_none()
        return _to_invitation(row) if row else None

    def list_pending(
        self, organization_id: UUID, roles: frozenset[Role], now: datetime
    ) -> list[Invitation]:
        rows = self._conn.execute(
            select(invitations)
            .where(invitations.c.organization_id == organization_id)
            .where(invitations.c.status == InvitationStatus.PENDING.value)
            .where(invitations.c.role.in_([r.value for r in roles]))
            .where(invitations.c.expires_at > now)
            .order_by(invitations.c.created_at)
        ).all()
        return [_to_invitation(row) for row in rows]
