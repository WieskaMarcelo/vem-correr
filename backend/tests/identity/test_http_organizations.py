"""Rotas HTTP de organizações (RF-06; CA-07). Casos de uso com fakes em memória."""

from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.identity.fakes import InMemoryOrganizationRepository
from tests.identity.test_http_sessions import FakeSessionUseCases
from tests.identity.test_login import AmbienteLogin
from tests.identity.test_register_user import SENHA_BOA
from vem_correr.modules.identity.application.organizations import (
    CreateOrganization,
    ListMyOrganizations,
)
from vem_correr.modules.identity.domain.audit import AuditAction
from vem_correr.modules.identity.interface.http import build_identity_router
from vem_correr.modules.identity.interface.organizations_http import (
    build_organizations_router,
)

ROTA = "/v1/identity/organizations"


class FakeOrganizationUseCases(FakeSessionUseCases):
    def __init__(self, amb: AmbienteLogin) -> None:
        super().__init__(amb)
        self.organizations = InMemoryOrganizationRepository()

    @contextmanager
    def create_organization(self) -> Iterator[CreateOrganization]:
        yield CreateOrganization(
            organizations=self.organizations, clock=self.clock, audit=self.audit
        )

    @contextmanager
    def list_my_organizations(self) -> Iterator[ListMyOrganizations]:
        yield ListMyOrganizations(organizations=self.organizations)


@pytest.fixture
def casos() -> FakeOrganizationUseCases:
    return FakeOrganizationUseCases(AmbienteLogin())


@pytest.fixture
def client(casos: FakeOrganizationUseCases) -> TestClient:
    app = FastAPI()
    app.include_router(build_identity_router(casos))
    app.include_router(build_organizations_router(casos))
    return TestClient(app, base_url="https://testserver")


def _entrar(client: TestClient) -> None:
    resposta = client.post(
        "/v1/identity/sessions", json={"email": "ana@exemplo.com", "password": SENHA_BOA}
    )
    assert resposta.status_code == 200


def test_ca07_cria_e_lista_como_owner(client: TestClient, casos: FakeOrganizationUseCases) -> None:
    _entrar(client)

    criada = client.post(ROTA, json={"name": "  Assessoria Vem "})

    assert criada.status_code == 201
    corpo = criada.json()
    assert (corpo["name"], corpo["role"]) == ("Assessoria Vem", "owner")
    assert client.get(ROTA).json() == {"organizations": [corpo]}
    assert casos.audit.actions()[-1] is AuditAction.ORGANIZATION_CREATED
    assert casos.audit.events[-1].ip == "testclient"


def test_nome_invalido_devolve_codigo_estavel(client: TestClient) -> None:
    _entrar(client)
    resposta = client.post(ROTA, json={"name": "A"})
    assert resposta.status_code == 422
    assert resposta.json()["code"] == "invalid_organization_name"


@pytest.mark.parametrize(("metodo", "corpo"), [("post", {"name": "Assessoria Vem"}), ("get", None)])
def test_sem_sessao_e_recusado(client: TestClient, metodo: str, corpo: object) -> None:
    resposta = client.request(metodo.upper(), ROTA, json=corpo)
    assert resposta.status_code == 401
    assert resposta.json()["code"] == "not_authenticated"


def test_cookie_invalido_e_recusado(client: TestClient) -> None:
    client.cookies.set("vc_session", "inventado")
    assert client.get(ROTA).status_code == 401


def test_nome_gigante_e_barrado_na_borda(client: TestClient) -> None:
    _entrar(client)
    assert client.post(ROTA, json={"name": "x" * 1001}).status_code == 422
