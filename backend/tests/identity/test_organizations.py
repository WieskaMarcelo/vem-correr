"""Casos de uso de organização (RF-06; CA-07)."""

from uuid import uuid4

import pytest

from tests.identity.fakes import FixedClock, InMemoryAuditLog, InMemoryOrganizationRepository
from vem_correr.modules.identity.application.organizations import (
    CreateOrganization,
    ListMyOrganizations,
)
from vem_correr.modules.identity.domain.audit import AuditAction
from vem_correr.modules.identity.domain.errors import InvalidOrganizationNameError
from vem_correr.modules.identity.domain.organization import Role


def _criar() -> tuple[CreateOrganization, InMemoryOrganizationRepository, InMemoryAuditLog]:
    repo, audit = InMemoryOrganizationRepository(), InMemoryAuditLog()
    return CreateOrganization(organizations=repo, clock=FixedClock(), audit=audit), repo, audit


def test_ca07_criador_vira_unico_owner_e_criacao_fica_na_auditoria() -> None:
    criar, repo, audit = _criar()
    ana = uuid4()

    resultado = criar.execute(actor_id=ana, name="Assessoria Vem", ip="203.0.113.7")

    assert resultado.role is Role.OWNER
    assert [(m.user_id, m.role) for m in repo.memberships] == [(ana, Role.OWNER)]
    (evento,) = audit.events
    assert evento.action is AuditAction.ORGANIZATION_CREATED
    assert (evento.user_id, evento.organization_id, evento.ip) == (
        ana,
        resultado.organization.id,
        "203.0.113.7",
    )


def test_nome_invalido_nao_cria_nem_audita() -> None:
    criar, repo, audit = _criar()
    with pytest.raises(InvalidOrganizationNameError):
        criar.execute(actor_id=uuid4(), name=" ")
    assert repo.organizations == {}
    assert audit.events == []


def test_lista_so_as_organizacoes_do_usuario_em_ordem_de_nome() -> None:
    criar, repo, _ = _criar()
    ana, bruno = uuid4(), uuid4()
    criar.execute(actor_id=ana, name="Zeta Run")
    criar.execute(actor_id=ana, name="alfa corredores")
    criar.execute(actor_id=bruno, name="Do Bruno")

    lista = ListMyOrganizations(organizations=repo).execute(ana)

    assert [(o.organization.name.value, o.role) for o in lista] == [
        ("alfa corredores", Role.OWNER),
        ("Zeta Run", Role.OWNER),
    ]
