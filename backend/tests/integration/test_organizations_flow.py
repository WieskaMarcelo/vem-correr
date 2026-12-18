"""Fluxo ponta a ponta do RF-06 com app real e PostgreSQL no papel da aplicação (CA-07)."""

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.integration.test_registration_flow import _cadastrar, _confirmar, _login


def _conta_logada(client: TestClient, outbox: Path, email: str) -> None:
    _cadastrar(client, email)
    _confirmar(client, outbox)
    for arquivo in outbox.glob("*.json"):
        arquivo.unlink()
    assert _login(client, email=email) == 200


def test_ca07_cria_organizacao_vira_owner_e_fica_na_auditoria(
    client: TestClient, engine: Engine, outbox: Path
) -> None:
    _conta_logada(client, outbox, "ana@exemplo.com")

    criada = client.post("/v1/identity/organizations", json={"name": "Assessoria Vem"})

    assert criada.status_code == 201
    org = criada.json()
    assert (org["name"], org["role"]) == ("Assessoria Vem", "owner")
    lista = client.get("/v1/identity/organizations").json()["organizations"]
    assert lista == [org]
    with engine.connect() as conn:
        owners = conn.execute(
            text("select count(*) from identity.memberships where role = 'owner'")
        ).scalar_one()
        evento = conn.execute(
            text(
                "select organization_id::text, user_id is not null from identity.audit_events"
                " where action = 'organization_created'"
            )
        ).one()
    assert owners == 1
    assert tuple(evento) == (org["id"], True)


def test_cada_pessoa_ve_so_as_suas_organizacoes(client: TestClient, outbox: Path) -> None:
    _conta_logada(client, outbox, "ana@exemplo.com")
    client.post("/v1/identity/organizations", json={"name": "Da Ana"})
    client.delete("/v1/identity/sessions/current")

    _conta_logada(client, outbox, "bia@exemplo.com")

    assert client.get("/v1/identity/organizations").json() == {"organizations": []}


def test_sem_sessao_nao_cria_organizacao(client: TestClient) -> None:
    resposta = client.post("/v1/identity/organizations", json={"name": "Assessoria Vem"})
    assert resposta.status_code == 401
