"""Rotas HTTP de convites (RF-08, RF-10; CA-10)."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.identity.test_http_sessions import FakeSessionUseCases, _entrar
from tests.identity.test_login import AmbienteLogin
from vem_correr.modules.identity.domain.audit import AuditAction
from vem_correr.modules.identity.interface.http import build_identity_router

BASE = "/v1/identity"


@pytest.fixture
def casos() -> FakeSessionUseCases:
    return FakeSessionUseCases(AmbienteLogin())


def _client(casos: FakeSessionUseCases) -> TestClient:
    app = FastAPI()
    app.include_router(build_identity_router(casos))
    return TestClient(app, base_url="https://testserver")


@pytest.fixture
def client(casos: FakeSessionUseCases) -> TestClient:
    client = _client(casos)
    assert _entrar(client) == 200
    assert client.post(f"{BASE}/organizations", json={"name": "Pace Certo"}).status_code == 201
    return client


def test_sem_sessao_responde_401(casos: FakeSessionUseCases) -> None:
    anonimo = _client(casos)
    assert anonimo.get(f"{BASE}/invitations").status_code == 401
    corpo = {"email": "bia@exemplo.com", "role": "athlete"}
    assert anonimo.post(f"{BASE}/invitations", json=corpo).status_code == 401
    assert (
        anonimo.delete(f"{BASE}/invitations/{'0' * 8}-0000-4000-8000-{'0' * 12}").status_code == 401
    )
    assert anonimo.post(f"{BASE}/invitation-acceptances", json={"token": "x"}).status_code == 401
    assert casos.tenant_users == []


def test_convidar_listar_e_cancelar(client: TestClient, casos: FakeSessionUseCases) -> None:
    criado = client.post(f"{BASE}/invitations", json={"email": "Bia@Exemplo.com", "role": "coach"})

    assert criado.status_code == 201
    convite = criado.json()
    assert (convite["email"], convite["role"]) == ("bia@exemplo.com", "coach")
    assert convite["expires_at"].startswith("2026-12-19")  # relógio fixo em 12/12 + 7 dias
    assert "token" not in criado.text
    assert client.get(f"{BASE}/invitations").json() == {"invitations": [convite]}

    cancelado = client.delete(f"{BASE}/invitations/{convite['id']}")

    assert cancelado.status_code == 204
    assert client.get(f"{BASE}/invitations").json() == {"invitations": []}
    assert casos.audit.actions()[-2:] == [
        AuditAction.INVITATION_CREATED,
        AuditAction.INVITATION_CANCELLED,
    ]


def test_papel_invalido_e_recusado_pela_validacao(client: TestClient) -> None:
    resposta = client.post(f"{BASE}/invitations", json={"email": "b@exemplo.com", "role": "admin"})
    assert resposta.status_code == 422


def test_convidar_quem_ja_e_membro_responde_409(client: TestClient) -> None:
    resposta = client.post(
        f"{BASE}/invitations", json={"email": "ana@exemplo.com", "role": "owner"}
    )
    assert resposta.status_code == 409
    assert resposta.json()["code"] == "already_member"


def test_cancelar_convite_inexistente_responde_404(client: TestClient) -> None:
    resposta = client.delete(f"{BASE}/invitations/{'1' * 8}-1111-4111-8111-{'1' * 12}")
    assert resposta.status_code == 404
    assert resposta.json()["code"] == "invitation_not_found"


def test_sem_organizacao_ativa_responde_409(casos: FakeSessionUseCases) -> None:
    client = _client(casos)
    _entrar(client)
    resposta = client.get(f"{BASE}/invitations")
    assert resposta.status_code == 409
    assert resposta.json()["code"] == "no_active_organization"


def test_link_invalido_responde_400(client: TestClient) -> None:
    resposta = client.post(f"{BASE}/invitation-acceptances", json={"token": "inventado"})
    assert resposta.status_code == 400
    assert resposta.json()["code"] == "invalid_invitation"
