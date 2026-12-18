"""Casos de uso de convites (RF-08, RF-09, RF-10, RF-15; CA-09, CA-10)."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from tests.identity.fakes import (
    FakeEmailSender,
    FakeTokenService,
    FixedClock,
    InMemoryAuditLog,
    InMemoryInvitationRepository,
    InMemoryOrganizationRepository,
    InMemorySessionRepository,
    InMemoryUserRepository,
    RecordingTenantScope,
)
from vem_correr.modules.identity.application.invitations import (
    AcceptInvitation,
    CancelInvitation,
    InviteMember,
    ListInvitations,
)
from vem_correr.modules.identity.domain.audit import AuditAction
from vem_correr.modules.identity.domain.errors import (
    ActionNotAllowedError,
    AlreadyMemberError,
    ExpiredInvitationError,
    InvalidEmailError,
    InvalidInvitationTokenError,
    InvitationNotFoundError,
    NoActiveOrganizationError,
)
from vem_correr.modules.identity.domain.invitation import INVITATION_TTL, InvitationStatus
from vem_correr.modules.identity.domain.organization import (
    Membership,
    Organization,
    OrganizationName,
    Role,
)
from vem_correr.modules.identity.domain.session import Session
from vem_correr.modules.identity.domain.user import User
from vem_correr.modules.identity.domain.value_objects import EmailAddress, PersonName

AGORA = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def _pessoa(nome: str, email: str) -> User:
    return User.register(
        name=PersonName.parse(nome),
        email=EmailAddress.parse(email),
        password_hash="h",
        verification_token_hash=f"v-{email}",
        consents=[],
        now=AGORA,
    )


class Ambiente:
    def __init__(self) -> None:
        self.clock = FixedClock(AGORA)
        self.users = InMemoryUserRepository()
        self.organizations = InMemoryOrganizationRepository()
        self.invitations = InMemoryInvitationRepository()
        self.sessions = InMemorySessionRepository()
        self.tenant = RecordingTenantScope()
        self.tokens = FakeTokenService()
        self.email = FakeEmailSender()
        self.audit = InMemoryAuditLog()
        self.ana = _pessoa("Ana Dona", "ana@exemplo.com")
        self.users.add(self.ana)
        org, dono = Organization.found(
            name=OrganizationName.parse("Pace Certo"), founder_id=self.ana.id, now=AGORA
        )
        self.org = org
        self.organizations.add(org, dono)
        self.sessao_ana = self._sessao(self.ana, ativa=True)

    def _sessao(self, user: User, *, ativa: bool) -> Session:
        sessao = Session.open(user_id=user.id, token_hash=f"s-{user.id}", now=AGORA)
        if ativa:
            sessao.active_organization_id = self.org.id
        self.sessions.add(sessao)
        return sessao

    def membro(self, nome: str, email: str, role: Role) -> tuple[User, Session]:
        user = _pessoa(nome, email)
        self.users.add(user)
        self.organizations.add_member(Membership(uuid4(), self.org.id, user.id, role, AGORA))
        return user, self._sessao(user, ativa=True)

    def convidar(
        self,
        email: str = "bia@exemplo.com",
        role: Role = Role.ATHLETE,
        *,
        actor: User | None = None,
        sessao: Session | None = None,
    ) -> str:
        InviteMember(
            organizations=self.organizations,
            invitations=self.invitations,
            users=self.users,
            tenant=self.tenant,
            tokens=self.tokens,
            email_sender=self.email,
            clock=self.clock,
            audit=self.audit,
        ).execute(
            actor=actor or self.ana,
            session=sessao or self.sessao_ana,
            email=email,
            role=role,
            ip="203.0.113.9",
        )
        return self.email.invitations[-1].raw_token

    def listar(self, user: User, sessao: Session) -> list[str]:
        convites = ListInvitations(
            organizations=self.organizations,
            invitations=self.invitations,
            tenant=self.tenant,
            clock=self.clock,
        ).execute(user_id=user.id, session=sessao)
        return [c.email.value for c in convites]

    def cancelar(self, user: User, sessao: Session, invitation_id: UUID) -> None:
        CancelInvitation(
            organizations=self.organizations,
            invitations=self.invitations,
            tenant=self.tenant,
            clock=self.clock,
            audit=self.audit,
        ).execute(user_id=user.id, session=sessao, invitation_id=invitation_id)

    def aceitar(self, user: User, sessao: Session, token: str, quando: datetime = AGORA) -> Role:
        return (
            AcceptInvitation(
                organizations=self.organizations,
                invitations=self.invitations,
                sessions=self.sessions,
                tenant=self.tenant,
                tokens=self.tokens,
                clock=FixedClock(quando),
                audit=self.audit,
            )
            .execute(user=user, session=sessao, raw_token=token, ip="198.51.100.4")
            .role
        )

    def convidada(self) -> tuple[User, Session]:
        bia = _pessoa("Bia Atleta", "bia@exemplo.com")
        self.users.add(bia)
        return bia, self._sessao(bia, ativa=False)


@pytest.fixture
def amb() -> Ambiente:
    return Ambiente()


def test_owner_convida_e_o_email_leva_o_link_com_o_nome_da_organizacao(amb: Ambiente) -> None:
    token = amb.convidar("  Bia@Exemplo.com ", Role.COACH)

    [enviado] = amb.email.invitations
    assert enviado.to.value == "bia@exemplo.com"
    assert (enviado.organization_name, enviado.inviter_name) == ("Pace Certo", "Ana Dona")
    [convite] = amb.invitations.invitations.values()
    assert convite.token_hash == amb.tokens.hash(token) != token  # RNF-02
    assert (convite.role, convite.organization_id) == (Role.COACH, amb.org.id)
    assert amb.tenant.entered == [amb.org.id]
    [evento] = amb.audit.events
    assert (evento.action, evento.organization_id, evento.user_id, evento.ip) == (
        AuditAction.INVITATION_CREATED,
        amb.org.id,
        amb.ana.id,
        "203.0.113.9",
    )


def test_email_invalido_e_recusado(amb: Ambiente) -> None:
    with pytest.raises(InvalidEmailError):
        amb.convidar("nao-e-email")


@pytest.mark.parametrize("papel", [Role.COACH, Role.OWNER])
def test_ca10_coach_nao_convida_coach_nem_owner(amb: Ambiente, papel: Role) -> None:
    caio, sessao = amb.membro("Caio Coach", "caio@exemplo.com", Role.COACH)
    with pytest.raises(ActionNotAllowedError):
        amb.convidar("novo@exemplo.com", papel, actor=caio, sessao=sessao)
    assert amb.email.invitations == []


def test_coach_convida_atleta(amb: Ambiente) -> None:
    caio, sessao = amb.membro("Caio Coach", "caio@exemplo.com", Role.COACH)
    amb.convidar("nova@exemplo.com", Role.ATHLETE, actor=caio, sessao=sessao)
    assert len(amb.email.invitations) == 1


def test_atleta_nao_convida_ninguem(amb: Ambiente) -> None:
    dani, sessao = amb.membro("Dani", "dani@exemplo.com", Role.ATHLETE)
    with pytest.raises(ActionNotAllowedError):
        amb.convidar("nova@exemplo.com", Role.ATHLETE, actor=dani, sessao=sessao)


def test_sem_organizacao_ativa_nao_convida(amb: Ambiente) -> None:
    amb.sessao_ana.active_organization_id = None
    with pytest.raises(NoActiveOrganizationError):
        amb.convidar()
    assert amb.tenant.entered == []


def test_rf09_vinculo_removido_perde_o_acesso_na_hora(amb: Ambiente) -> None:
    caio, sessao = amb.membro("Caio Coach", "caio@exemplo.com", Role.COACH)
    amb.organizations.memberships = [
        m for m in amb.organizations.memberships if m.user_id != caio.id
    ]
    with pytest.raises(NoActiveOrganizationError):
        amb.convidar(actor=caio, sessao=sessao)
    assert amb.tenant.entered == []


def test_quem_ja_e_membro_nao_e_convidado(amb: Ambiente) -> None:
    amb.membro("Caio Coach", "caio@exemplo.com", Role.COACH)
    with pytest.raises(AlreadyMemberError):
        amb.convidar("caio@exemplo.com")


def test_convidar_de_novo_cancela_o_link_anterior(amb: Ambiente) -> None:
    antigo = amb.convidar()
    novo = amb.convidar()
    bia, sessao = amb.convidada()

    with pytest.raises(InvalidInvitationTokenError):
        amb.aceitar(bia, sessao, antigo)
    assert amb.aceitar(bia, sessao, novo) is Role.ATHLETE


def test_aceitar_cria_o_vinculo_ativa_a_organizacao_e_audita(amb: Ambiente) -> None:
    token = amb.convidar(role=Role.COACH)
    bia, sessao = amb.convidada()
    amb.tenant.entered.clear()

    papel = amb.aceitar(bia, sessao, token)

    assert papel is Role.COACH
    assert sessao.active_organization_id == amb.org.id
    assert amb.tenant.entered == [amb.org.id]
    assert amb.audit.actions()[-1] is AuditAction.INVITATION_ACCEPTED
    assert amb.audit.events[-1].user_id == bia.id


def test_aceite_e_de_uso_unico(amb: Ambiente) -> None:
    token = amb.convidar()
    bia, sessao = amb.convidada()
    amb.aceitar(bia, sessao, token)
    with pytest.raises(AlreadyMemberError):
        amb.aceitar(bia, sessao, token)


def test_ca09_convite_vencido_e_recusado(amb: Ambiente) -> None:
    token = amb.convidar()
    bia, sessao = amb.convidada()
    with pytest.raises(ExpiredInvitationError):
        amb.aceitar(bia, sessao, token, AGORA + INVITATION_TTL + timedelta(seconds=1))
    assert amb.tenant.entered == [amb.org.id]  # só a entrada de quem convidou


def test_outra_conta_nao_aceita_o_convite(amb: Ambiente) -> None:
    token = amb.convidar()
    intrusa = _pessoa("Eva", "eva@exemplo.com")
    amb.users.add(intrusa)
    with pytest.raises(InvalidInvitationTokenError):
        amb.aceitar(intrusa, amb._sessao(intrusa, ativa=False), token)


def test_token_desconhecido_e_recusado(amb: Ambiente) -> None:
    bia, sessao = amb.convidada()
    with pytest.raises(InvalidInvitationTokenError):
        amb.aceitar(bia, sessao, "inventado")


def test_lista_de_convites_respeita_o_papel(amb: Ambiente) -> None:
    amb.convidar("atleta@exemplo.com", Role.ATHLETE)
    amb.convidar("coach@exemplo.com", Role.COACH)
    caio, sessao_caio = amb.membro("Caio Coach", "caio@exemplo.com", Role.COACH)
    dani, sessao_dani = amb.membro("Dani", "dani@exemplo.com", Role.ATHLETE)

    assert amb.listar(amb.ana, amb.sessao_ana) == ["atleta@exemplo.com", "coach@exemplo.com"]
    assert amb.listar(caio, sessao_caio) == ["atleta@exemplo.com"]
    with pytest.raises(ActionNotAllowedError):
        amb.listar(dani, sessao_dani)


def test_lista_esconde_convites_vencidos_e_encerrados(amb: Ambiente) -> None:
    amb.convidar("velho@exemplo.com")
    amb.clock = FixedClock(AGORA + INVITATION_TTL)
    amb.convidar("novo@exemplo.com")
    assert amb.listar(amb.ana, amb.sessao_ana) == ["novo@exemplo.com"]


def test_cancelar_encerra_o_convite_e_audita(amb: Ambiente) -> None:
    token = amb.convidar()
    [convite] = amb.invitations.invitations.values()

    amb.cancelar(amb.ana, amb.sessao_ana, convite.id)

    assert convite.status is InvitationStatus.CANCELLED
    assert amb.audit.actions()[-1] is AuditAction.INVITATION_CANCELLED
    bia, sessao = amb.convidada()
    with pytest.raises(InvalidInvitationTokenError):
        amb.aceitar(bia, sessao, token)


def test_coach_nao_cancela_convite_de_coach(amb: Ambiente) -> None:
    amb.convidar("coach@exemplo.com", Role.COACH)
    [convite] = amb.invitations.invitations.values()
    caio, sessao = amb.membro("Caio Coach", "caio@exemplo.com", Role.COACH)
    with pytest.raises(ActionNotAllowedError):
        amb.cancelar(caio, sessao, convite.id)
    assert convite.is_pending


def test_cancelar_convite_inexistente_ou_encerrado_responde_nao_encontrado(amb: Ambiente) -> None:
    with pytest.raises(InvitationNotFoundError):
        amb.cancelar(amb.ana, amb.sessao_ana, uuid4())
    amb.convidar()
    [convite] = amb.invitations.invitations.values()
    amb.cancelar(amb.ana, amb.sessao_ana, convite.id)
    with pytest.raises(InvitationNotFoundError):
        amb.cancelar(amb.ana, amb.sessao_ana, convite.id)
