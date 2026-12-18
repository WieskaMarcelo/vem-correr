"""Casos de uso de organizações (RF-06, RF-07, RF-11; CA-07, CA-12)."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from tests.identity.fakes import (
    FixedClock,
    InMemoryAuditLog,
    InMemoryOrganizationRepository,
    InMemorySessionRepository,
)
from vem_correr.modules.identity.application.organizations import (
    CreateOrganization,
    ListMyOrganizations,
    SwitchActiveOrganization,
)
from vem_correr.modules.identity.domain.audit import AuditAction
from vem_correr.modules.identity.domain.errors import (
    InvalidOrganizationNameError,
    OrganizationNotFoundError,
)
from vem_correr.modules.identity.domain.organization import Membership, Role
from vem_correr.modules.identity.domain.session import Session

AGORA = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


class Ambiente:
    def __init__(self) -> None:
        self.clock = FixedClock(AGORA)
        self.organizations = InMemoryOrganizationRepository()
        self.sessions = InMemorySessionRepository()
        self.audit = InMemoryAuditLog()
        self.ana = uuid4()
        self.sessao = Session.open(user_id=self.ana, token_hash="sha::ana", now=AGORA)
        self.sessions.add(self.sessao)

    def criar(self, nome: str = "Pace Certo", *, user_id: UUID | None = None) -> UUID:
        dono = user_id or self.ana
        sessao = (
            self.sessao
            if dono == self.ana
            else Session.open(user_id=dono, token_hash=f"sha::{dono}", now=AGORA)
        )
        resultado = CreateOrganization(
            organizations=self.organizations,
            sessions=self.sessions,
            clock=self.clock,
            audit=self.audit,
        ).execute(user_id=dono, session=sessao, name=nome, ip="203.0.113.7")
        return resultado.organization.id

    def listar(self) -> ListMyOrganizations:
        return ListMyOrganizations(organizations=self.organizations)

    def trocar(self) -> SwitchActiveOrganization:
        return SwitchActiveOrganization(organizations=self.organizations, sessions=self.sessions)


def test_ca07_quem_cria_vira_o_unico_owner_e_a_criacao_fica_na_auditoria() -> None:
    amb = Ambiente()

    org_id = amb.criar()

    vinculos = [m for m in amb.organizations.memberships if m.organization_id == org_id]
    assert [(v.user_id, v.role) for v in vinculos] == [(amb.ana, Role.OWNER)]
    [evento] = amb.audit.events
    assert evento.action is AuditAction.ORGANIZATION_CREATED
    assert evento.user_id == amb.ana
    assert evento.organization_id == org_id
    assert evento.ip == "203.0.113.7"
    assert evento.occurred_at == AGORA


def test_a_organizacao_criada_vira_a_ativa_da_sessao() -> None:
    amb = Ambiente()

    org_id = amb.criar()

    sessao = amb.sessions.get_by_token_hash("sha::ana")
    assert sessao is not None
    assert sessao.active_organization_id == org_id


def test_nome_invalido_nao_cria_nada() -> None:
    amb = Ambiente()

    with pytest.raises(InvalidOrganizationNameError):
        amb.criar(" ")

    assert amb.organizations.organizations == {}
    assert amb.audit.events == []


def test_lista_so_as_organizacoes_da_pessoa_com_o_papel_e_a_ativa() -> None:
    amb = Ambiente()
    primeira = amb.criar("Zona Sul Runners")
    segunda = amb.criar("Assessoria Pace Certo")
    amb.criar("De outra pessoa", user_id=uuid4())

    visao = amb.listar().execute(user_id=amb.ana, session=amb.sessao)

    # Ordem alfabética, para a tela ficar estável.
    assert [(o.organization.id, o.role) for o in visao.organizations] == [
        (segunda, Role.OWNER),
        (primeira, Role.OWNER),
    ]
    assert visao.active_organization_id == segunda


def test_organizacao_ativa_sem_vinculo_nao_e_devolvida() -> None:
    """RF-09: quem perdeu o vínculo não continua com a organização ativa."""
    amb = Ambiente()
    amb.sessao.active_organization_id = uuid4()

    visao = amb.listar().execute(user_id=amb.ana, session=amb.sessao)

    assert visao.active_organization_id is None


def test_ca12_trocar_de_organizacao_muda_a_ativa_e_o_papel_sem_novo_login() -> None:
    amb = Ambiente()
    propria = amb.criar("Pace Certo")
    outra_dona = uuid4()
    outra = amb.criar("Clube Y", user_id=outra_dona)
    amb.organizations.add_member(
        Membership(
            id=uuid4(), organization_id=outra, user_id=amb.ana, role=Role.COACH, created_at=AGORA
        )
    )

    ativa = amb.trocar().execute(user_id=amb.ana, session=amb.sessao, organization_id=outra)

    assert ativa.role is Role.COACH
    assert amb.sessao.active_organization_id == outra
    assert amb.sessions.get_by_token_hash("sha::ana") is amb.sessao
    assert propria != outra


def test_rf11_trocar_para_organizacao_sem_vinculo_responde_nao_encontrado() -> None:
    amb = Ambiente()
    minha = amb.criar("Pace Certo")
    alheia = amb.criar("Clube Y", user_id=uuid4())
    amb.sessao.active_organization_id = minha

    with pytest.raises(OrganizationNotFoundError):
        amb.trocar().execute(user_id=amb.ana, session=amb.sessao, organization_id=alheia)
    with pytest.raises(OrganizationNotFoundError):
        amb.trocar().execute(user_id=amb.ana, session=amb.sessao, organization_id=uuid4())

    assert amb.sessao.active_organization_id == minha
