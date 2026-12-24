"""Log de auditoria da organização para o Owner (RF-10, RF-15)."""

from datetime import timedelta
from uuid import UUID, uuid4

import pytest

from tests.identity.test_members import AGORA, Ambiente
from vem_correr.modules.identity.application.audit_trail import (
    AUDIT_PAGE_SIZE,
    ListAuditEvents,
)
from vem_correr.modules.identity.domain.audit import AuditAction, AuditEntry, AuditEvent
from vem_correr.modules.identity.domain.errors import (
    ActionNotAllowedError,
    NoActiveOrganizationError,
)
from vem_correr.modules.identity.domain.organization import Role


@pytest.fixture
def amb() -> Ambiente:
    amb = Ambiente()
    amb.audit.names[amb.ana] = "Ana Dona"
    return amb


def _listar(amb: Ambiente, user_id: UUID) -> list[AuditEntry]:
    caso = ListAuditEvents(organizations=amb.orgs, tenant=amb.tenant, trail=amb.audit)
    return caso.execute(user_id=user_id, session=amb.sessao(user_id))


def test_owner_ve_os_eventos_da_organizacao_do_mais_recente_ao_mais_antigo(amb: Ambiente) -> None:
    org = amb.org.id
    amb.audit.record(
        AuditEvent(AuditAction.ORGANIZATION_CREATED, AGORA, user_id=amb.ana, organization_id=org)
    )
    amb.audit.record(
        AuditEvent(
            AuditAction.INVITATION_CREATED,
            AGORA + timedelta(minutes=5),
            user_id=amb.ana,
            organization_id=org,
        )
    )
    # De outra organização e sem organização (login): não aparecem.
    amb.audit.record(AuditEvent(AuditAction.MEMBER_LEFT, AGORA, organization_id=uuid4()))
    amb.audit.record(AuditEvent(AuditAction.LOGIN_SUCCEEDED, AGORA, user_id=amb.ana))

    eventos = _listar(amb, amb.ana)

    assert [(e.action, e.actor_name) for e in eventos] == [
        (AuditAction.INVITATION_CREATED, "Ana Dona"),
        (AuditAction.ORGANIZATION_CREATED, "Ana Dona"),
    ]
    assert amb.tenant.entered == [org]


@pytest.mark.parametrize("papel", [Role.COACH, Role.ATHLETE])
def test_rf10_so_o_owner_ve_a_auditoria(amb: Ambiente, papel: Role) -> None:
    pessoa, _ = amb.membro("Bia Lima", papel)

    with pytest.raises(ActionNotAllowedError):
        _listar(amb, pessoa)


def test_quem_nao_e_membro_nao_ve_nada(amb: Ambiente) -> None:
    with pytest.raises(NoActiveOrganizationError):
        _listar(amb, uuid4())


def test_mostra_no_maximo_uma_pagina(amb: Ambiente) -> None:
    for i in range(AUDIT_PAGE_SIZE + 5):
        amb.audit.record(
            AuditEvent(
                AuditAction.MEMBER_ROLE_CHANGED,
                AGORA + timedelta(seconds=i),
                user_id=amb.ana,
                organization_id=amb.org.id,
            )
        )

    assert len(_listar(amb, amb.ana)) == AUDIT_PAGE_SIZE
