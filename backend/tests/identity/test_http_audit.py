"""Rota HTTP do log de auditoria da organização (RF-10, RF-15)."""

import pytest

from tests.identity.test_http_members import BASE, _client
from tests.identity.test_http_sessions import FakeSessionUseCases, _entrar
from tests.identity.test_login import AmbienteLogin
from vem_correr.modules.identity.domain.organization import Membership, Role


@pytest.fixture
def casos() -> FakeSessionUseCases:
    return FakeSessionUseCases(AmbienteLogin())


def test_sem_sessao_responde_401(casos: FakeSessionUseCases) -> None:
    assert _client(casos).get(f"{BASE}/audit-events").status_code == 401
    assert casos.tenant_users == []


def test_sem_organizacao_ativa_responde_erro(casos: FakeSessionUseCases) -> None:
    client = _client(casos)
    assert _entrar(client) == 200

    resposta = client.get(f"{BASE}/audit-events")

    assert resposta.status_code == 409
    assert resposta.json()["code"] == "no_active_organization"


def test_owner_ve_a_criacao_da_organizacao_sem_ip(casos: FakeSessionUseCases) -> None:
    client = _client(casos)
    assert _entrar(client) == 200
    assert client.post(f"{BASE}/organizations", json={"name": "Pace Certo"}).status_code == 201

    [evento] = client.get(f"{BASE}/audit-events").json()["events"]

    assert evento["action"] == "organization_created"
    assert set(evento) == {"id", "action", "occurred_at", "actor_name"}


def test_coach_recebe_403(casos: FakeSessionUseCases) -> None:
    dona = _client(casos)
    assert _entrar(dona) == 200
    assert dona.post(f"{BASE}/organizations", json={"name": "Pace Certo"}).status_code == 201
    [org_id] = casos.organizations.organizations
    [vinculo] = casos.organizations.memberships
    # A mesma pessoa vira Coach: a permissão é recalculada a cada requisição (ADR-0003).
    casos.organizations.memberships[0] = Membership(
        vinculo.id, org_id, vinculo.user_id, Role.COACH, vinculo.created_at
    )

    resposta = dona.get(f"{BASE}/audit-events")

    assert resposta.status_code == 403
    assert resposta.json()["code"] == "forbidden"
