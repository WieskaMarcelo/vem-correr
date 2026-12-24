"""Fluxo ponta a ponta do RF-01 com app real, PostgreSQL e e-mail em arquivo (CA-01).

Aqui as transações são confirmadas de verdade, então as tabelas são limpas antes
e depois de cada teste.
"""

import json
import logging
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from tests.identity.fakes import FakeBreachedPasswordChecker
from vem_correr.app import create_app
from vem_correr.settings import Settings

SENHA = "corrida-longa-42"


@pytest.fixture
def limpo(engine: Engine) -> Iterator[None]:
    def limpar() -> None:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "TRUNCATE identity.invitations, identity.memberships, identity.organizations,"
                    " identity.rate_limit_hits, identity.audit_events,"
                    " identity.sessions, identity.login_failures,"
                    " identity.consents, identity.users"
                )
            )

    limpar()
    yield
    limpar()


@pytest.fixture
def outbox(tmp_path: Path) -> Path:
    return tmp_path / "outbox"


@pytest.fixture
def client(app_engine: Engine, database_url: str, outbox: Path, limpo: None) -> TestClient:
    settings = Settings(
        database_url=database_url,
        email_backend="file",
        dev_outbox_dir=outbox,
        app_base_url="http://localhost:5173",
        terms_version="t-1",
        privacy_version="p-1",
    )
    app = create_app(
        settings,
        engine=app_engine,
        breached_passwords=FakeBreachedPasswordChecker({"1234567890"}),
    )
    return TestClient(app, base_url="https://testserver")


def _cadastrar(client: TestClient, email: str = "ana@exemplo.com") -> int:
    resposta = client.post(
        "/v1/identity/registrations",
        json={
            "name": "Ana Silva",
            "email": email,
            "password": SENHA,
            "accepted_terms_version": "t-1",
            "accepted_privacy_version": "p-1",
        },
    )
    status_code: int = resposta.status_code
    return status_code


def _status(engine: Engine, email: str) -> str:
    with engine.connect() as conn:
        return str(
            conn.execute(
                text("select status from identity.users where email = :e"), {"e": email}
            ).scalar_one()
        )


def test_ca01_cadastro_e_confirmacao_ponta_a_ponta(
    client: TestClient, engine: Engine, outbox: Path
) -> None:
    assert _cadastrar(client) == 202
    assert _status(engine, "ana@exemplo.com") == "pending_verification"

    arquivos = list(outbox.glob("*.json"))
    assert len(arquivos) == 1
    email = json.loads(arquivos[0].read_text(encoding="utf-8"))
    assert email["to"] == "ana@exemplo.com"
    assert email["token"] in email["body"]

    resposta = client.post("/v1/identity/email-verifications", json={"token": email["token"]})

    assert resposta.status_code == 200
    assert _status(engine, "ana@exemplo.com") == "active"


def test_senha_e_token_nao_ficam_no_banco_em_texto_puro(
    client: TestClient, engine: Engine, outbox: Path
) -> None:
    _cadastrar(client)
    token = json.loads(next(outbox.glob("*.json")).read_text(encoding="utf-8"))["token"]

    with engine.connect() as conn:
        linha = conn.execute(
            text("select password_hash, email_verification_token_hash from identity.users")
        ).one()

    assert linha.password_hash.startswith("$argon2id$")
    assert SENHA not in linha.password_hash
    assert linha.email_verification_token_hash != token


def test_token_nao_aparece_no_log(
    client: TestClient, outbox: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level("DEBUG"):
        _cadastrar(client)
    token = json.loads(next(outbox.glob("*.json")).read_text(encoding="utf-8"))["token"]

    assert "verification_email_written" in caplog.text
    assert token not in caplog.text
    assert SENHA not in caplog.text


def test_falha_no_envio_desfaz_o_cadastro(client: TestClient, engine: Engine, outbox: Path) -> None:
    outbox.parent.mkdir(parents=True, exist_ok=True)
    outbox.write_text("um arquivo no lugar da pasta faz o envio falhar")

    with pytest.raises(OSError):
        _cadastrar(client)

    with engine.connect() as conn:
        assert conn.execute(text("select count(*) from identity.users")).scalar_one() == 0


def test_reenvio_gera_novo_link_que_ativa_a_conta(
    client: TestClient, engine: Engine, outbox: Path
) -> None:
    _cadastrar(client)
    assert client.get("/v1/identity/legal-documents").json() == {
        "terms_of_use": "t-1",
        "privacy_policy": "p-1",
    }

    resposta = client.post("/v1/identity/verification-resends", json={"email": "ana@exemplo.com"})

    assert resposta.status_code == 202
    arquivos = sorted(outbox.glob("*.json"), key=lambda p: p.stat().st_mtime)
    assert len(arquivos) == 2
    novo_token = json.loads(arquivos[-1].read_text(encoding="utf-8"))["token"]
    client.post("/v1/identity/email-verifications", json={"token": novo_token})
    assert _status(engine, "ana@exemplo.com") == "active"


def _confirmar(client: TestClient, outbox: Path, email: str = "ana@exemplo.com") -> None:
    token = _ultimo_token(outbox, email, assunto="Confirme seu e-mail")
    client.post("/v1/identity/email-verifications", json={"token": token})


def _ultimo_token(outbox: Path, email: str, *, assunto: str) -> str:
    """Token do e-mail mais recente com esse assunto. Filtrar pelo assunto evita pegar o
    link errado quando dois e-mails são gravados no mesmo segundo."""
    mensagens = [json.loads(p.read_text(encoding="utf-8")) for p in outbox.glob("*.json")]
    escolhidas = [m for m in mensagens if m["to"] == email and m["subject"].startswith(assunto)]
    return str(max(escolhidas, key=lambda m: m["created_at"])["token"])


def _login(client: TestClient, senha: str = SENHA, email: str = "ana@exemplo.com") -> int:
    resposta = client.post("/v1/identity/sessions", json={"email": email, "password": senha})
    status_code: int = resposta.status_code
    return status_code


def test_rf02_login_me_e_logout_ponta_a_ponta(client: TestClient, outbox: Path) -> None:
    _cadastrar(client)
    assert _login(client) == 403  # CA-01: ainda não confirmado
    _confirmar(client, outbox)

    assert _login(client) == 200
    assert client.get("/v1/identity/me").json()["email"] == "ana@exemplo.com"
    cookie_antigo = client.cookies.get("vc_session")
    assert cookie_antigo

    assert client.delete("/v1/identity/sessions/current").status_code == 204
    client.cookies.set("vc_session", cookie_antigo)
    assert client.get("/v1/identity/me").status_code == 401  # CA-21


def test_ca06_falhas_sao_gravadas_mesmo_com_a_transacao_do_login_desfeita(
    client: TestClient, outbox: Path, engine: Engine
) -> None:
    _cadastrar(client)
    _confirmar(client, outbox)

    for _ in range(5):
        assert _login(client, senha="senha-errada-123") == 401

    assert _login(client) == 429
    with engine.connect() as conn:
        falhas = conn.execute(text("select count(*) from identity.login_failures")).scalar_one()
    assert falhas == 5


def test_rf03_recuperacao_de_senha_ponta_a_ponta(
    client: TestClient, outbox: Path, caplog: pytest.LogCaptureFixture
) -> None:
    _cadastrar(client)
    _confirmar(client, outbox)
    assert _login(client) == 200
    for arquivo in outbox.glob("*.json"):
        arquivo.unlink()

    with caplog.at_level(logging.DEBUG):
        pedido = client.post("/v1/identity/password-resets", json={"email": "ana@exemplo.com"})
    assert pedido.status_code == 202
    mensagem = json.loads(next(outbox.glob("*.json")).read_text(encoding="utf-8"))
    token = mensagem["token"]
    assert f"/redefinir-senha?token={token}" in mensagem["body"]
    assert token not in caplog.text  # RNF-05

    nova = "outra frase longa para correr"
    troca = client.post(
        "/v1/identity/password-reset-confirmations", json={"token": token, "password": nova}
    )

    assert troca.status_code == 200
    assert client.get("/v1/identity/me").status_code == 401  # CA-05: sessão encerrada
    assert _login(client) == 401
    assert _login(client, nova) == 200
    reuso = client.post(
        "/v1/identity/password-reset-confirmations", json={"token": token, "password": nova}
    )
    assert reuso.status_code == 400  # CA-04


def test_ca06_bloqueio_e_falhas_ficam_na_auditoria(
    client: TestClient, engine: Engine, outbox: Path
) -> None:
    _cadastrar(client)
    _confirmar(client, outbox)
    for _ in range(5):
        assert _login(client, "senha errada qualquer") == 401
    assert _login(client) == 429
    assert _login(client) == 429

    with engine.connect() as conn:
        acoes = conn.execute(
            text("SELECT action, ip IS NOT NULL FROM identity.audit_events ORDER BY occurred_at")
        ).all()
    assert [a for a, _ in acoes] == ["login_failed"] * 5 + ["login_blocked"] * 2
    assert all(tem_ip for _, tem_ip in acoes)


def test_rnf03_limite_por_ip_nas_rotas_que_enviam_email(client: TestClient) -> None:
    respostas = [
        client.post("/v1/identity/password-resets", json={"email": f"p{i}@exemplo.com"})
        for i in range(10)
    ]
    assert {r.status_code for r in respostas} == {202}

    # Cadastro, reenvio e recuperação contam juntos.
    bloqueada = client.post("/v1/identity/verification-resends", json={"email": "x@exemplo.com"})

    assert bloqueada.status_code == 429
    assert bloqueada.json()["code"] == "too_many_requests"
    assert int(bloqueada.headers["Retry-After"]) > 0
    assert _cadastrar(client, "nova@exemplo.com") == 429
    assert _login(client) != 429  # o login tem limite próprio


def test_ca07_organizacao_ponta_a_ponta_com_rls(
    client: TestClient, outbox: Path, engine: Engine
) -> None:
    _cadastrar(client)
    _confirmar(client, outbox)
    assert _login(client) == 200

    criada = client.post("/v1/identity/organizations", json={"name": "Pace Certo"})
    assert criada.status_code == 201
    org = criada.json()
    assert org["role"] == "owner"

    lista = client.get("/v1/identity/organizations").json()
    assert lista == {"organizations": [org], "active_organization_id": org["id"]}

    # RF-11: organização inexistente ou alheia responde "não encontrado".
    alheia = client.put(
        "/v1/identity/sessions/current/active-organization",
        json={"organization_id": "00000000-0000-4000-8000-000000000000"},
    )
    assert alheia.status_code == 404
    trocar = client.put(
        "/v1/identity/sessions/current/active-organization", json={"organization_id": org["id"]}
    )
    assert trocar.status_code == 200

    with engine.connect() as conn:
        evento = conn.execute(
            text(
                "SELECT organization_id::text, user_id IS NOT NULL FROM identity.audit_events"
                " WHERE action = 'organization_created'"
            )
        ).one()
    assert tuple(evento) == (org["id"], True)


def test_rf08_convite_ponta_a_ponta_com_rls(
    client: TestClient, outbox: Path, engine: Engine
) -> None:
    _cadastrar(client)
    _confirmar(client, outbox)
    assert _login(client) == 200
    org = client.post("/v1/identity/organizations", json={"name": "Pace Certo"}).json()
    convite = client.post(
        "/v1/identity/invitations", json={"email": "bia@exemplo.com", "role": "coach"}
    )
    assert convite.status_code == 201
    token_convite = _ultimo_token(outbox, "bia@exemplo.com", assunto="Convite para")
    assert client.get("/v1/identity/invitations").json()["invitations"] == [convite.json()]
    client.delete("/v1/identity/sessions/current")

    # Eva, com outra conta, não consegue usar o link (o banco nem mostra o convite).
    _cadastrar(client, "eva@exemplo.com")
    _confirmar(client, outbox, "eva@exemplo.com")
    assert _login(client, email="eva@exemplo.com") == 200
    alheio = client.post("/v1/identity/invitation-acceptances", json={"token": token_convite})
    assert alheio.json()["code"] == "invalid_invitation"
    client.delete("/v1/identity/sessions/current")

    _cadastrar(client, "bia@exemplo.com")
    _confirmar(client, outbox, "bia@exemplo.com")
    assert _login(client, email="bia@exemplo.com") == 200
    aceito = client.post("/v1/identity/invitation-acceptances", json={"token": token_convite})

    assert aceito.status_code == 200
    assert aceito.json() == {"id": org["id"], "name": "Pace Certo", "role": "coach"}
    assert client.get("/v1/identity/organizations").json()["active_organization_id"] == org["id"]
    # Uso único.
    repetido = client.post("/v1/identity/invitation-acceptances", json={"token": token_convite})
    assert repetido.json()["code"] == "already_member"
    # CA-10: como Coach, Bia não convida outro Coach.
    negado = client.post(
        "/v1/identity/invitations", json={"email": "caio@exemplo.com", "role": "coach"}
    )
    assert (negado.status_code, negado.json()["code"]) == (403, "forbidden")

    with engine.connect() as conn:
        acoes = (
            conn.execute(
                text("SELECT action FROM identity.audit_events WHERE organization_id IS NOT NULL")
            )
            .scalars()
            .all()
        )
    assert sorted(acoes) == ["invitation_accepted", "invitation_created", "organization_created"]


def test_rf09_membros_ponta_a_ponta_com_rls(client: TestClient, outbox: Path) -> None:
    ana = TestClient(client.app, base_url="https://testserver")
    bia = TestClient(client.app, base_url="https://testserver")
    for pessoa, email in ((ana, "ana@exemplo.com"), (bia, "bia@exemplo.com")):
        _cadastrar(pessoa, email)
        _confirmar(pessoa, outbox, email)
        assert _login(pessoa, email=email) == 200
    ana.post("/v1/identity/organizations", json={"name": "Pace Certo"})
    ana.post("/v1/identity/invitations", json={"email": "bia@exemplo.com", "role": "coach"})
    token = _ultimo_token(outbox, "bia@exemplo.com", assunto="Convite para")
    assert bia.post("/v1/identity/invitation-acceptances", json={"token": token}).is_success

    membros = ana.get("/v1/identity/members").json()["members"]
    assert sorted((m["email"], m["role"]) for m in membros) == [
        ("ana@exemplo.com", "owner"),
        ("bia@exemplo.com", "coach"),
    ]
    vinculo_bia = next(m["id"] for m in membros if m["email"] == "bia@exemplo.com")
    # Bia, como Coach, só vê atletas (nenhum ainda) e não gerencia ninguém (RF-10).
    assert bia.get("/v1/identity/members").json() == {"members": []}
    assert bia.delete(f"/v1/identity/members/{vinculo_bia}").status_code == 403

    # CA-08: Ana é a única Owner e não pode sair.
    assert ana.delete("/v1/identity/members/me").json()["code"] == "last_owner"

    mudou = ana.patch(f"/v1/identity/members/{vinculo_bia}", json={"role": "athlete"})
    assert mudou.json()["role"] == "athlete"
    assert ana.delete(f"/v1/identity/members/{vinculo_bia}").status_code == 204

    # CA-11: na próxima requisição, Bia já não age na organização.
    negado = bia.get("/v1/identity/members")
    assert (negado.status_code, negado.json()["code"]) == (409, "no_active_organization")
    assert bia.get("/v1/identity/organizations").json() == {
        "organizations": [],
        "active_organization_id": None,
    }


def test_rf15_owner_le_a_auditoria_so_da_propria_organizacao(
    client: TestClient, outbox: Path
) -> None:
    ana = TestClient(client.app, base_url="https://testserver")
    bia = TestClient(client.app, base_url="https://testserver")
    for pessoa, email in ((ana, "ana@exemplo.com"), (bia, "bia@exemplo.com")):
        _cadastrar(pessoa, email)
        _confirmar(pessoa, outbox, email)
        assert _login(pessoa, email=email) == 200
    ana.post("/v1/identity/organizations", json={"name": "Pace Certo"})
    bia.post("/v1/identity/organizations", json={"name": "Ritmo Bom"})
    ana.post("/v1/identity/invitations", json={"email": "bia@exemplo.com", "role": "coach"})

    eventos = ana.get("/v1/identity/audit-events").json()["events"]

    # Mais recente primeiro; o login (sem organização) e a organização da Bia ficam fora.
    assert [(e["action"], e["actor_name"]) for e in eventos] == [
        ("invitation_created", "Ana Silva"),
        ("organization_created", "Ana Silva"),
    ]
    assert [e["action"] for e in bia.get("/v1/identity/audit-events").json()["events"]] == [
        "organization_created"
    ]


def test_adr0009_atras_da_borda_o_ip_real_vai_para_a_auditoria(
    app_engine: Engine, engine: Engine, database_url: str, outbox: Path, limpo: None
) -> None:
    segredo = "s" * 40
    settings = Settings(
        database_url=database_url,
        email_backend="file",
        dev_outbox_dir=outbox,
        app_base_url="http://localhost:5173",
        terms_version="t-1",
        privacy_version="p-1",
        proxy_secret=segredo,
    )
    app = create_app(settings, engine=app_engine, breached_passwords=FakeBreachedPasswordChecker())
    borda = TestClient(
        app,
        base_url="https://testserver",
        headers={"X-Vem-Correr-Proxy-Secret": segredo, "X-Vem-Correr-Client-IP": "203.0.113.50"},
    )

    assert TestClient(app).get("/health").json() == {"status": "ok"}
    assert TestClient(app).get("/v1/identity/legal-documents").status_code == 403
    assert _login(borda, email="ninguem@exemplo.com") == 401

    with engine.connect() as conn:
        ips = conn.execute(text("SELECT ip FROM identity.audit_events")).scalars().all()
    assert ips == ["203.0.113.50"]


def test_segredo_curto_impede_a_api_de_subir(app_engine: Engine, database_url: str) -> None:
    settings = Settings(
        database_url=database_url,
        email_backend="file",
        dev_outbox_dir=Path("saida"),
        app_base_url="http://localhost:5173",
        terms_version="t-1",
        privacy_version="p-1",
        proxy_secret="curto",
    )
    with pytest.raises(RuntimeError, match="PROXY_SECRET"):
        create_app(settings, engine=app_engine, breached_passwords=FakeBreachedPasswordChecker())
