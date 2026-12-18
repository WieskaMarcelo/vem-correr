"""Rotas HTTP de organizações (RF-06, RF-07, RF-11; CA-07, CA-12)."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.identity.test_http_sessions import FakeSessionUseCases, _entrar
from tests.identity.test_login import AmbienteLogin
from vem_correr.modules.identity.domain.audit import AuditAction
from vem_correr.modules.identity.domain.organization import (
    Membership,
    Organization,
    OrganizationName,
    Role,
)
from vem_correr.modules.identity.interface.http import build_identity_router


@pytest.fixture
def casos() -> FakeSessionUseCases:
    return FakeSessionUseCases(AmbienteLogin())


@pytest.fixture
def client(casos: FakeSessionUseCases) -> TestClient:
    app = FastAPI()
    app.include_router(build_identity_router(casos))
    client = TestClient(app, base_url="https://testserver")
    assert _entrar(client) == 200
    return client


def _ana(casos: FakeSessionUseCases) -> UUID:
    [sessao] = casos.sessions.sessions.values()
    return sessao.user_id


def test_sem_sessao_as_rotas_de_organizacao_respondem_401(casos: FakeSessionUseCases) -> None:
    app = FastAPI()
    app.include_router(build_identity_router(casos))
    anonimo = TestClient(app, base_url="https://testserver")

    assert anonimo.get("/v1/identity/organizations").status_code == 401
    assert anonimo.post("/v1/identity/organizations", json={"name": "X Y"}).status_code == 401
    resposta = anonimo.put(
        "/v1/identity/sessions/current/active-organization",
        json={"organization_id": str(uuid4())},
    )
    assert resposta.status_code == 401
    assert casos.tenant_users == []


def test_ca07_criar_organizacao_responde_201_com_papel_owner(
    client: TestClient, casos: FakeSessionUseCases
) -> None:
    resposta = client.post("/v1/identity/organizations", json={"name": "  Pace Certo "})

    assert resposta.status_code == 201
    corpo = resposta.json()
    assert corpo["name"] == "Pace Certo"
    assert corpo["role"] == "owner"
    assert AuditAction.ORGANIZATION_CREATED in casos.audit.actions()
    # O contexto do banco é aberto em nome de quem está logado (ADR-0006).
    assert casos.tenant_users == [_ana(casos)]


def test_nome_invalido_responde_422_com_codigo(client: TestClient) -> None:
    resposta = client.post("/v1/identity/organizations", json={"name": "x"})
    assert resposta.status_code == 422
    assert resposta.json()["code"] == "invalid_organization_name"


def test_listar_devolve_as_organizacoes_e_a_ativa(client: TestClient) -> None:
    assert client.get("/v1/identity/organizations").json() == {
        "organizations": [],
        "active_organization_id": None,
    }
    criada = client.post("/v1/identity/organizations", json={"name": "Pace Certo"}).json()

    resposta = client.get("/v1/identity/organizations")

    assert resposta.status_code == 200
    assert resposta.json() == {
        "organizations": [criada],
        "active_organization_id": criada["id"],
    }


def test_ca12_trocar_a_organizacao_ativa(client: TestClient, casos: FakeSessionUseCases) -> None:
    client.post("/v1/identity/organizations", json={"name": "Pace Certo"})
    agora = datetime(2026, 12, 18, tzinfo=UTC)
    outra = Organization.found(
        name=OrganizationName.parse("Clube Y"), founder_id=uuid4(), now=agora
    )
    casos.organizations.add(*outra)
    casos.organizations.add_member(
        Membership(
            id=uuid4(),
            organization_id=outra[0].id,
            user_id=_ana(casos),
            role=Role.COACH,
            created_at=agora,
        )
    )

    resposta = client.put(
        "/v1/identity/sessions/current/active-organization",
        json={"organization_id": str(outra[0].id)},
    )

    assert resposta.status_code == 200
    assert resposta.json() == {"id": str(outra[0].id), "name": "Clube Y", "role": "coach"}
    lista = client.get("/v1/identity/organizations").json()
    assert lista["active_organization_id"] == str(outra[0].id)


def test_rf11_trocar_para_organizacao_alheia_responde_404(client: TestClient) -> None:
    resposta = client.put(
        "/v1/identity/sessions/current/active-organization",
        json={"organization_id": str(uuid4())},
    )
    assert resposta.status_code == 404
    assert resposta.json()["code"] == "organization_not_found"


def test_id_malformado_e_recusado_pela_validacao(client: TestClient) -> None:
    resposta = client.put(
        "/v1/identity/sessions/current/active-organization",
        json={"organization_id": "nao-e-uuid"},
    )
    assert resposta.status_code == 422
