"""Camada HTTP do módulo de identidade (RF-01, CA-01, CA-02).

Testa só a interface: os casos de uso rodam com os fakes em memória.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import timedelta
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.identity.fakes import (
    FakeLegalDocuments,
    FixedClock,
    InMemoryAuditLog,
    InMemoryInvitationRepository,
    InMemoryLoginAttempts,
    InMemoryOrganizationRepository,
    InMemoryRequestLog,
    InMemorySessionRepository,
    RecordingTenantScope,
)
from tests.identity.test_register_user import SENHA_BOA, SENHA_VAZADA, Ambiente
from vem_correr.modules.identity.application.audit_trail import ListAuditEvents
from vem_correr.modules.identity.application.confirm_email import ConfirmEmail
from vem_correr.modules.identity.application.invitations import (
    AcceptInvitation,
    CancelInvitation,
    InviteMember,
    ListInvitations,
)
from vem_correr.modules.identity.application.members import (
    ChangeMemberRole,
    LeaveOrganization,
    ListMembers,
    RemoveMember,
)
from vem_correr.modules.identity.application.organizations import (
    CreateOrganization,
    ListMyOrganizations,
    SwitchActiveOrganization,
)
from vem_correr.modules.identity.application.password_reset import (
    RequestPasswordReset,
    ResetPassword,
)
from vem_correr.modules.identity.application.rate_limit import ThrottleRequests
from vem_correr.modules.identity.application.register_user import RegisterUser
from vem_correr.modules.identity.application.resend_verification import ResendVerification
from vem_correr.modules.identity.application.sessions import Authenticate, Login, Logout
from vem_correr.modules.identity.domain.user import User, UserStatus
from vem_correr.modules.identity.domain.value_objects import EmailAddress
from vem_correr.modules.identity.interface.http import build_identity_router

RESPOSTA_UNIFORME = (
    "Se os dados estiverem corretos, enviaremos um link de confirmação para o e-mail informado."
)


class FakeUseCases:
    def __init__(self, amb: Ambiente) -> None:
        self.amb = amb
        self.clock = amb.clock
        self.sessions = InMemorySessionRepository()
        self.attempts = InMemoryLoginAttempts()
        self.audit = InMemoryAuditLog()
        self.requests = InMemoryRequestLog()
        self.organizations = InMemoryOrganizationRepository()
        self.tenant_users: list[UUID] = []
        self.invitations = InMemoryInvitationRepository()
        self.tenant = RecordingTenantScope()

    @contextmanager
    def register_user(self) -> Iterator[RegisterUser]:
        yield self.amb.caso_de_uso

    @contextmanager
    def confirm_email(self) -> Iterator[ConfirmEmail]:
        yield ConfirmEmail(users=self.amb.users, tokens=self.amb.tokens, clock=self.clock)

    @contextmanager
    def resend_verification(self) -> Iterator[ResendVerification]:
        yield ResendVerification(
            users=self.amb.users,
            tokens=self.amb.tokens,
            email_sender=self.amb.email,
            clock=self.clock,
        )

    def legal_documents(self) -> FakeLegalDocuments:
        return self.amb.legal

    @contextmanager
    def login(self) -> Iterator[Login]:
        yield Login(
            users=self.amb.users,
            sessions=self.sessions,
            attempts=self.attempts,
            password_hasher=self.amb.hasher,
            tokens=self.amb.tokens,
            clock=self.clock,
            audit=self.audit,
            dummy_password_hash=self.amb.hasher.hash("senha-ficticia-para-tempo-constante"),
        )

    @contextmanager
    def authenticate(self) -> Iterator[Authenticate]:
        yield Authenticate(
            users=self.amb.users, sessions=self.sessions, tokens=self.amb.tokens, clock=self.clock
        )

    @contextmanager
    def logout(self) -> Iterator[Logout]:
        yield Logout(sessions=self.sessions, tokens=self.amb.tokens)

    @contextmanager
    def throttle(self) -> Iterator[ThrottleRequests]:
        yield ThrottleRequests(requests=self.requests, clock=self.clock)

    @contextmanager
    def request_password_reset(self) -> Iterator[RequestPasswordReset]:
        yield RequestPasswordReset(
            users=self.amb.users,
            tokens=self.amb.tokens,
            email_sender=self.amb.email,
            clock=self.clock,
            audit=self.audit,
        )

    @contextmanager
    def reset_password(self) -> Iterator[ResetPassword]:
        yield ResetPassword(
            users=self.amb.users,
            sessions=self.sessions,
            attempts=self.attempts,
            password_hasher=self.amb.hasher,
            breached_passwords=self.amb.breached,
            tokens=self.amb.tokens,
            clock=self.clock,
            audit=self.audit,
        )

    @contextmanager
    def create_organization(self, user_id: UUID) -> Iterator[CreateOrganization]:
        self.tenant_users.append(user_id)
        yield CreateOrganization(
            organizations=self.organizations,
            sessions=self.sessions,
            clock=self.clock,
            audit=self.audit,
        )

    @contextmanager
    def list_my_organizations(self, user_id: UUID) -> Iterator[ListMyOrganizations]:
        self.tenant_users.append(user_id)
        yield ListMyOrganizations(organizations=self.organizations)

    @contextmanager
    def switch_active_organization(self, user_id: UUID) -> Iterator[SwitchActiveOrganization]:
        self.tenant_users.append(user_id)
        yield SwitchActiveOrganization(organizations=self.organizations, sessions=self.sessions)

    @contextmanager
    def invite_member(self, user: User) -> Iterator[InviteMember]:
        self.tenant_users.append(user.id)
        yield InviteMember(
            organizations=self.organizations,
            invitations=self.invitations,
            users=self.amb.users,
            tenant=self.tenant,
            tokens=self.amb.tokens,
            email_sender=self.amb.email,
            clock=self.clock,
            audit=self.audit,
        )

    @contextmanager
    def list_invitations(self, user: User) -> Iterator[ListInvitations]:
        self.tenant_users.append(user.id)
        yield ListInvitations(
            organizations=self.organizations,
            invitations=self.invitations,
            tenant=self.tenant,
            clock=self.clock,
        )

    @contextmanager
    def cancel_invitation(self, user: User) -> Iterator[CancelInvitation]:
        self.tenant_users.append(user.id)
        yield CancelInvitation(
            organizations=self.organizations,
            invitations=self.invitations,
            tenant=self.tenant,
            clock=self.clock,
            audit=self.audit,
        )

    @contextmanager
    def accept_invitation(self, user: User) -> Iterator[AcceptInvitation]:
        self.tenant_users.append(user.id)
        yield AcceptInvitation(
            organizations=self.organizations,
            invitations=self.invitations,
            sessions=self.sessions,
            tenant=self.tenant,
            tokens=self.amb.tokens,
            clock=self.clock,
            audit=self.audit,
        )

    @contextmanager
    def list_audit_events(self, user_id: UUID) -> Iterator[ListAuditEvents]:
        self.tenant_users.append(user_id)
        yield ListAuditEvents(
            organizations=self.organizations, tenant=self.tenant, trail=self.audit
        )

    @contextmanager
    def list_members(self, user_id: UUID) -> Iterator[ListMembers]:
        self.tenant_users.append(user_id)
        yield ListMembers(organizations=self.organizations, tenant=self.tenant)

    @contextmanager
    def change_member_role(self, user_id: UUID) -> Iterator[ChangeMemberRole]:
        self.tenant_users.append(user_id)
        yield ChangeMemberRole(
            organizations=self.organizations,
            tenant=self.tenant,
            clock=self.clock,
            audit=self.audit,
        )

    @contextmanager
    def remove_member(self, user_id: UUID) -> Iterator[RemoveMember]:
        self.tenant_users.append(user_id)
        yield RemoveMember(
            organizations=self.organizations,
            tenant=self.tenant,
            clock=self.clock,
            audit=self.audit,
        )

    @contextmanager
    def leave_organization(self, user_id: UUID) -> Iterator[LeaveOrganization]:
        self.tenant_users.append(user_id)
        yield LeaveOrganization(
            organizations=self.organizations,
            sessions=self.sessions,
            tenant=self.tenant,
            clock=self.clock,
            audit=self.audit,
        )


@pytest.fixture
def amb() -> Ambiente:
    return Ambiente()


@pytest.fixture
def casos(amb: Ambiente) -> FakeUseCases:
    return FakeUseCases(amb)


@pytest.fixture
def client(casos: FakeUseCases) -> TestClient:
    app = FastAPI()
    app.include_router(build_identity_router(casos))
    return TestClient(app)


def _cadastro(**mudancas: str) -> dict[str, str]:
    corpo = {
        "name": "Ana Silva",
        "email": "ana@exemplo.com",
        "password": SENHA_BOA,
        "accepted_terms_version": "2026-12-01",
        "accepted_privacy_version": "2026-12-01",
    }
    corpo.update(mudancas)
    return corpo


def test_versoes_vigentes_dos_documentos_legais(client: TestClient) -> None:
    resposta = client.get("/v1/identity/legal-documents")
    assert resposta.status_code == 200
    assert resposta.json() == {"terms_of_use": "2026-12-01", "privacy_policy": "2026-12-01"}


def test_ca01_cadastro_responde_202_e_envia_email(client: TestClient, amb: Ambiente) -> None:
    resposta = client.post("/v1/identity/registrations", json=_cadastro())

    assert resposta.status_code == 202
    assert resposta.json() == {"detail": RESPOSTA_UNIFORME}
    assert len(amb.email.sent) == 1


def test_cadastro_com_email_existente_tem_resposta_identica(client: TestClient) -> None:
    primeira = client.post("/v1/identity/registrations", json=_cadastro())
    segunda = client.post("/v1/identity/registrations", json=_cadastro(name="Outra"))

    assert (segunda.status_code, segunda.json()) == (primeira.status_code, primeira.json())


def test_ca02_senha_vazada_responde_422_com_motivo(client: TestClient, amb: Ambiente) -> None:
    resposta = client.post("/v1/identity/registrations", json=_cadastro(password=SENHA_VAZADA))

    assert resposta.status_code == 422
    assert resposta.json()["code"] == "breached_password"
    assert "vazament" in resposta.json()["detail"]
    assert amb.email.sent == []


@pytest.mark.parametrize(
    ("mudanca", "codigo"),
    [
        ({"password": "curta"}, "weak_password"),
        ({"email": "invalido"}, "invalid_email"),
        ({"name": "   "}, "invalid_name"),
        ({"accepted_terms_version": "velha"}, "consent_required"),
    ],
)
def test_erros_de_regra_viram_422_com_codigo(
    client: TestClient, mudanca: dict[str, str], codigo: str
) -> None:
    resposta = client.post("/v1/identity/registrations", json=_cadastro(**mudanca))
    assert resposta.status_code == 422
    assert resposta.json()["code"] == codigo


def test_corpo_incompleto_e_recusado(client: TestClient) -> None:
    resposta = client.post("/v1/identity/registrations", json={"email": "ana@exemplo.com"})
    assert resposta.status_code == 422


def test_senha_nunca_aparece_na_resposta_de_erro(client: TestClient) -> None:
    resposta = client.post("/v1/identity/registrations", json=_cadastro(password=SENHA_VAZADA))
    assert SENHA_VAZADA not in resposta.text


def test_confirmacao_com_token_valido_ativa_a_conta(client: TestClient, amb: Ambiente) -> None:
    client.post("/v1/identity/registrations", json=_cadastro())
    token = amb.email.sent[0].raw_token

    resposta = client.post("/v1/identity/email-verifications", json={"token": token})

    assert resposta.status_code == 200
    usuario = amb.users.get_by_email(EmailAddress.parse("ana@exemplo.com"))
    assert usuario is not None
    assert usuario.status is UserStatus.ACTIVE


def test_confirmacao_com_token_invalido_responde_400(client: TestClient) -> None:
    resposta = client.post("/v1/identity/email-verifications", json={"token": "nao-existe"})
    assert resposta.status_code == 400
    assert resposta.json()["code"] == "invalid_verification_token"


def test_confirmacao_com_token_vencido_responde_400(
    client: TestClient, amb: Ambiente, casos: FakeUseCases
) -> None:
    client.post("/v1/identity/registrations", json=_cadastro())
    casos.clock = FixedClock(amb.clock.now() + timedelta(hours=25))

    resposta = client.post(
        "/v1/identity/email-verifications", json={"token": amb.email.sent[0].raw_token}
    )

    assert resposta.status_code == 400
    assert resposta.json()["code"] == "expired_verification_token"


def test_reenvio_tem_resposta_uniforme_exista_ou_nao_a_conta(
    client: TestClient, amb: Ambiente
) -> None:
    client.post("/v1/identity/registrations", json=_cadastro())

    existente = client.post("/v1/identity/verification-resends", json={"email": "ana@exemplo.com"})
    inexistente = client.post("/v1/identity/verification-resends", json={"email": "x@exemplo.com"})

    assert existente.status_code == inexistente.status_code == 202
    assert existente.json() == inexistente.json() == {"detail": RESPOSTA_UNIFORME}
    assert len(amb.email.sent) == 2


def test_rotas_aparecem_no_openapi(client: TestClient) -> None:
    caminhos = client.get("/openapi.json").json()["paths"]
    assert {
        "/v1/identity/legal-documents",
        "/v1/identity/registrations",
        "/v1/identity/email-verifications",
        "/v1/identity/verification-resends",
    } <= set(caminhos)
