"""Convite (RF-08, RF-10; CA-09, CA-10)."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from vem_correr.modules.identity.domain.errors import (
    ActionNotAllowedError,
    ExpiredInvitationError,
    InvalidInvitationTokenError,
)
from vem_correr.modules.identity.domain.invitation import (
    INVITATION_TTL,
    Invitation,
    InvitationStatus,
    ensure_can_manage_invitation,
    visible_roles,
)
from vem_correr.modules.identity.domain.organization import Role
from vem_correr.modules.identity.domain.value_objects import EmailAddress

AGORA = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
BIA = EmailAddress.parse("bia@exemplo.com")


def _convite(role: Role = Role.ATHLETE) -> Invitation:
    return Invitation.issue(
        organization_id=uuid4(),
        email=BIA,
        role=role,
        token_hash="hash",
        invited_by=uuid4(),
        now=AGORA,
    )


def test_convite_nasce_pendente_e_vale_7_dias() -> None:
    convite = _convite()
    assert convite.status is InvitationStatus.PENDING
    assert convite.expires_at == AGORA + INVITATION_TTL == AGORA + timedelta(days=7)


def test_aceitar_cria_vinculo_com_o_papel_do_convite_e_encerra_o_convite() -> None:
    convite = _convite(Role.COACH)
    pessoa = uuid4()

    vinculo = convite.accept(user_id=pessoa, email=BIA, now=AGORA + timedelta(days=1))

    assert (vinculo.organization_id, vinculo.user_id, vinculo.role) == (
        convite.organization_id,
        pessoa,
        Role.COACH,
    )
    assert convite.status is InvitationStatus.ACCEPTED
    assert convite.accepted_by == pessoa


def test_ca09_convite_com_mais_de_7_dias_e_recusado_como_expirado() -> None:
    convite = _convite()
    with pytest.raises(ExpiredInvitationError):
        convite.accept(user_id=uuid4(), email=BIA, now=AGORA + INVITATION_TTL)
    assert convite.is_pending


def test_convite_e_de_uso_unico() -> None:
    convite = _convite()
    convite.accept(user_id=uuid4(), email=BIA, now=AGORA)
    with pytest.raises(InvalidInvitationTokenError):
        convite.accept(user_id=uuid4(), email=BIA, now=AGORA)


def test_convite_cancelado_nao_pode_ser_aceito() -> None:
    convite = _convite()
    convite.cancel(AGORA)
    with pytest.raises(InvalidInvitationTokenError):
        convite.accept(user_id=uuid4(), email=BIA, now=AGORA)


def test_so_o_email_convidado_aceita() -> None:
    convite = _convite()
    with pytest.raises(InvalidInvitationTokenError):
        convite.accept(user_id=uuid4(), email=EmailAddress.parse("outra@exemplo.com"), now=AGORA)


@pytest.mark.parametrize(
    ("quem", "papel", "permitido"),
    [
        (Role.OWNER, Role.OWNER, True),
        (Role.OWNER, Role.COACH, True),
        (Role.OWNER, Role.ATHLETE, True),
        (Role.COACH, Role.OWNER, False),
        (Role.COACH, Role.COACH, False),
        (Role.COACH, Role.ATHLETE, True),
        (Role.ATHLETE, Role.OWNER, False),
        (Role.ATHLETE, Role.COACH, False),
        (Role.ATHLETE, Role.ATHLETE, False),
    ],
)
def test_ca10_matriz_de_quem_convida_quem(quem: Role, papel: Role, permitido: bool) -> None:
    if permitido:
        ensure_can_manage_invitation(quem, papel)
    else:
        with pytest.raises(ActionNotAllowedError):
            ensure_can_manage_invitation(quem, papel)


def test_quem_ve_quais_convites() -> None:
    assert visible_roles(Role.OWNER) == frozenset(Role)
    assert visible_roles(Role.COACH) == frozenset({Role.ATHLETE})
    with pytest.raises(ActionNotAllowedError):
        visible_roles(Role.ATHLETE)
