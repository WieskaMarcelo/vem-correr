"""Rotas HTTP de membros (RF-09, RF-10; CA-08)."""

from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.identity.test_http_sessions import FakeSessionUseCases, _entrar
from tests.identity.test_login import AmbienteLogin
from vem_correr.modules.identity.domain.organization import Membership, Role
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


def _coach(casos: FakeSessionUseCases) -> str:
    [org_id] = casos.organizations.organizations
    vinculo = Membership(uuid4(), org_id, uuid4(), Role.COACH, casos.clock.now())
    casos.organizations.add_member(vinculo)
    casos.organizations.people[vinculo.user_id] = ("Caio Coach", "caio@exemplo.com")
    return str(vinculo.id)


def test_sem_sessao_responde_401(casos: FakeSessionUseCases) -> None:
    anonimo = _client(casos)
    alvo = str(uuid4())
    assert anonimo.get(f"{BASE}/members").status_code == 401
    assert anonimo.patch(f"{BASE}/members/{alvo}", json={"role": "coach"}).status_code == 401
    assert anonimo.delete(f"{BASE}/members/{alvo}").status_code == 401
    assert anonimo.delete(f"{BASE}/members/me").status_code == 401
    assert casos.tenant_users == []


def test_listar_mudar_papel_e_remover(client: TestClient, casos: FakeSessionUseCases) -> None:
    alvo = _coach(casos)

    membros = client.get(f"{BASE}/members").json()["members"]
    assert [(m["email"], m["role"]) for m in membros] == [
        ("caio@exemplo.com", "coach"),
        (membros[1]["email"], "owner"),
    ]

    mudou = client.patch(f"{BASE}/members/{alvo}", json={"role": "athlete"})
    assert mudou.status_code == 200
    assert mudou.json()["role"] == "athlete"

    assert client.delete(f"{BASE}/members/{alvo}").status_code == 204
    assert len(client.get(f"{BASE}/members").json()["members"]) == 1


def test_ca08_unico_owner_nao_sai(client: TestClient) -> None:
    resposta = client.delete(f"{BASE}/members/me")
    assert resposta.status_code == 409
    assert resposta.json()["code"] == "last_owner"


def test_sair_com_outro_owner(client: TestClient, casos: FakeSessionUseCases) -> None:
    alvo = _coach(casos)
    client.patch(f"{BASE}/members/{alvo}", json={"role": "owner"})

    assert client.delete(f"{BASE}/members/me").status_code == 204
    assert client.get(f"{BASE}/organizations").json()["organizations"] == []


def test_membro_inexistente_responde_404(client: TestClient) -> None:
    resposta = client.delete(f"{BASE}/members/{uuid4()}")
    assert (resposta.status_code, resposta.json()["code"]) == (404, "member_not_found")


def test_papel_invalido_e_recusado(client: TestClient, casos: FakeSessionUseCases) -> None:
    alvo = _coach(casos)
    assert client.patch(f"{BASE}/members/{alvo}", json={"role": "admin"}).status_code == 422
