"""Membros: listar, mudar papel, remover e sair (RF-09, RF-10, RF-15; CA-08, CA-11)."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from tests.identity.fakes import (
    FixedClock,
    InMemoryAuditLog,
    InMemoryOrganizationRepository,
    InMemorySessionRepository,
    RecordingTenantScope,
)
from vem_correr.modules.identity.application.members import (
    ChangeMemberRole,
    LeaveOrganization,
    ListMembers,
    RemoveMember,
)
from vem_correr.modules.identity.domain.audit import AuditAction
from vem_correr.modules.identity.domain.errors import (
    ActionNotAllowedError,
    LastOwnerError,
    MemberNotFoundError,
    NoActiveOrganizationError,
)
from vem_correr.modules.identity.domain.organization import (
    Membership,
    Organization,
    OrganizationName,
    Role,
)
from vem_correr.modules.identity.domain.session import Session

AGORA = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


class Ambiente:
    def __init__(self) -> None:
        self.clock = FixedClock(AGORA)
        self.orgs = InMemoryOrganizationRepository()
        self.sessions = InMemorySessionRepository()
        self.tenant = RecordingTenantScope()
        self.audit = InMemoryAuditLog()
        self.ana = uuid4()
        org, dono = Organization.found(
            name=OrganizationName.parse("Pace Certo"), founder_id=self.ana, now=AGORA
        )
        self.org = org
        self.orgs.add(org, dono)
        self.orgs.people[self.ana] = ("Ana Dona", "ana@exemplo.com")
        self.vinculo_ana = dono.id

    def sessao(self, user_id: UUID) -> Session:
        sessao = Session.open(user_id=user_id, token_hash=f"s-{user_id}", now=AGORA)
        sessao.active_organization_id = self.org.id
        self.sessions.add(sessao)
        return sessao

    def membro(self, nome: str, role: Role) -> tuple[UUID, UUID]:
        user_id = uuid4()
        vinculo = Membership(uuid4(), self.org.id, user_id, role, AGORA)
        self.orgs.add_member(vinculo)
        self.orgs.people[user_id] = (nome, f"{nome.split()[0].lower()}@exemplo.com")
        return user_id, vinculo.id

    def listar(self, user_id: UUID) -> list[tuple[str, Role]]:
        membros = ListMembers(organizations=self.orgs, tenant=self.tenant).execute(
            user_id=user_id, session=self.sessao(user_id)
        )
        return [(m.name.value, m.role) for m in membros]

    def mudar(self, user_id: UUID, vinculo: UUID, role: Role) -> Role:
        return (
            ChangeMemberRole(
                organizations=self.orgs, tenant=self.tenant, clock=self.clock, audit=self.audit
            )
            .execute(
                user_id=user_id, session=self.sessao(user_id), membership_id=vinculo, role=role
            )
            .role
        )

    def remover(self, user_id: UUID, vinculo: UUID) -> None:
        RemoveMember(
            organizations=self.orgs, tenant=self.tenant, clock=self.clock, audit=self.audit
        ).execute(user_id=user_id, session=self.sessao(user_id), membership_id=vinculo)

    def sair(self, user_id: UUID, sessao: Session | None = None) -> Session:
        sessao = sessao or self.sessao(user_id)
        LeaveOrganization(
            organizations=self.orgs,
            sessions=self.sessions,
            tenant=self.tenant,
            clock=self.clock,
            audit=self.audit,
        ).execute(user_id=user_id, session=sessao, ip="203.0.113.1")
        return sessao


@pytest.fixture
def amb() -> Ambiente:
    return Ambiente()


def test_rf10_lista_de_membros_por_papel(amb: Ambiente) -> None:
    caio, _ = amb.membro("Caio Coach", Role.COACH)
    dani, _ = amb.membro("Dani Atleta", Role.ATHLETE)

    assert amb.listar(amb.ana) == [
        ("Ana Dona", Role.OWNER),
        ("Caio Coach", Role.COACH),
        ("Dani Atleta", Role.ATHLETE),
    ]
    assert amb.listar(caio) == [("Dani Atleta", Role.ATHLETE)]
    with pytest.raises(ActionNotAllowedError):
        amb.listar(dani)
    assert set(amb.tenant.entered) == {amb.org.id}


def test_owner_muda_o_papel_e_fica_na_auditoria(amb: Ambiente) -> None:
    _, vinculo = amb.membro("Caio Coach", Role.COACH)

    assert amb.mudar(amb.ana, vinculo, Role.OWNER) is Role.OWNER

    [evento] = amb.audit.events
    assert (evento.action, evento.organization_id) == (
        AuditAction.MEMBER_ROLE_CHANGED,
        amb.org.id,
    )


def test_mudar_para_o_mesmo_papel_nao_faz_nada(amb: Ambiente) -> None:
    _, vinculo = amb.membro("Caio Coach", Role.COACH)
    assert amb.mudar(amb.ana, vinculo, Role.COACH) is Role.COACH
    assert amb.audit.events == []


@pytest.mark.parametrize("papel", [Role.COACH, Role.ATHLETE])
def test_rf10_so_owner_muda_papel_ou_remove(amb: Ambiente, papel: Role) -> None:
    quem, _ = amb.membro("Caio Coach", papel)
    _, alvo = amb.membro("Dani Atleta", Role.ATHLETE)
    with pytest.raises(ActionNotAllowedError):
        amb.mudar(quem, alvo, Role.COACH)
    with pytest.raises(ActionNotAllowedError):
        amb.remover(quem, alvo)


def test_ca08_unico_owner_nao_rebaixa_o_proprio_papel(amb: Ambiente) -> None:
    with pytest.raises(LastOwnerError):
        amb.mudar(amb.ana, amb.vinculo_ana, Role.COACH)


def test_ca08_unico_owner_nao_sai_nem_se_remove(amb: Ambiente) -> None:
    with pytest.raises(LastOwnerError):
        amb.sair(amb.ana)
    with pytest.raises(LastOwnerError):
        amb.remover(amb.ana, amb.vinculo_ana)
    assert amb.orgs.count_owners(amb.org.id) == 1


def test_com_outro_owner_o_owner_pode_sair(amb: Ambiente) -> None:
    _, vinculo = amb.membro("Bia Dona", Role.OWNER)
    sessao = amb.sair(amb.ana)
    assert sessao.active_organization_id is None
    assert amb.orgs.get_for_member(amb.org.id, amb.ana) is None
    assert amb.audit.actions() == [AuditAction.MEMBER_LEFT]
    assert amb.orgs.count_owners(amb.org.id) == 1
    assert vinculo in {m.id for m in amb.orgs.memberships}


def test_coach_e_atleta_podem_sair(amb: Ambiente) -> None:
    caio, _ = amb.membro("Caio Coach", Role.COACH)
    amb.sair(caio)
    assert amb.orgs.get_for_member(amb.org.id, caio) is None


def test_ca11_coach_removido_perde_o_acesso_na_proxima_requisicao(amb: Ambiente) -> None:
    caio, vinculo = amb.membro("Caio Coach", Role.COACH)
    sessao_caio = amb.sessao(caio)

    amb.remover(amb.ana, vinculo)

    assert amb.audit.actions() == [AuditAction.MEMBER_REMOVED]
    with pytest.raises(NoActiveOrganizationError):
        ListMembers(organizations=amb.orgs, tenant=amb.tenant).execute(
            user_id=caio, session=sessao_caio
        )


def test_vinculo_inexistente_ou_de_outra_organizacao_responde_nao_encontrado(
    amb: Ambiente,
) -> None:
    with pytest.raises(MemberNotFoundError):
        amb.remover(amb.ana, uuid4())
    with pytest.raises(MemberNotFoundError):
        amb.mudar(amb.ana, uuid4(), Role.COACH)
