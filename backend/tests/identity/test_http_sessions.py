"""Rotas HTTP de login, logout e usuário atual (RF-02, RNF-02, RNF-03; CA-01, CA-06, CA-21)."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.identity.test_http import FakeUseCases
from tests.identity.test_login import AmbienteLogin
from tests.identity.test_register_user import SENHA_BOA
from vem_correr.modules.identity.interface.http import SESSION_COOKIE, build_identity_router


class FakeSessionUseCases(FakeUseCases):
    """Usa os repositórios de sessão do AmbienteLogin, que já tem a conta confirmada."""

    def __init__(self, amb: AmbienteLogin) -> None:
        super().__init__(amb)
        self.sessions = amb.sessions
        self.attempts = amb.attempts


def _client(amb: AmbienteLogin) -> TestClient:
    app = FastAPI()
    app.include_router(build_identity_router(FakeSessionUseCases(amb)))
    # https: o cookie é Secure (RNF-02) e só é reenviado em conexão segura.
    return TestClient(app, base_url="https://testserver")


@pytest.fixture
def amb() -> AmbienteLogin:
    return AmbienteLogin()


def _entrar(client: TestClient, senha: str = SENHA_BOA) -> int:
    resposta = client.post(
        "/v1/identity/sessions", json={"email": "ana@exemplo.com", "password": senha}
    )
    status_code: int = resposta.status_code
    return status_code


def test_login_define_cookie_seguro_e_devolve_o_usuario(amb: AmbienteLogin) -> None:
    client = _client(amb)
    resposta = client.post(
        "/v1/identity/sessions", json={"email": "ana@exemplo.com", "password": SENHA_BOA}
    )

    assert resposta.status_code == 200
    assert resposta.json()["user"]["email"] == "ana@exemplo.com"
    assert "password" not in resposta.text
    cookie = resposta.headers["set-cookie"]
    assert cookie.startswith(f"{SESSION_COOKIE}=")
    for atributo in ("HttpOnly", "Secure", "SameSite=lax", "Path=/", "Max-Age=2592000"):
        assert atributo.lower() in cookie.lower()


def test_me_com_sessao_devolve_o_usuario(amb: AmbienteLogin) -> None:
    client = _client(amb)
    _entrar(client)

    resposta = client.get("/v1/identity/me")

    assert resposta.status_code == 200
    assert resposta.json()["email"] == "ana@exemplo.com"


def test_me_sem_sessao_responde_401(amb: AmbienteLogin) -> None:
    resposta = _client(amb).get("/v1/identity/me")
    assert resposta.status_code == 401
    assert resposta.json()["code"] == "not_authenticated"


def test_ca21_cookie_antigo_nao_vale_depois_do_logout(amb: AmbienteLogin) -> None:
    client = _client(amb)
    _entrar(client)
    cookie_antigo = client.cookies.get(SESSION_COOKIE)
    assert cookie_antigo

    resposta = client.delete("/v1/identity/sessions/current")
    assert resposta.status_code == 204

    client.cookies.set(SESSION_COOKIE, cookie_antigo)
    assert client.get("/v1/identity/me").status_code == 401


def test_logout_sem_sessao_responde_204(amb: AmbienteLogin) -> None:
    assert _client(amb).delete("/v1/identity/sessions/current").status_code == 204


def test_credenciais_invalidas_respondem_401(amb: AmbienteLogin) -> None:
    resposta = _client(amb).post(
        "/v1/identity/sessions", json={"email": "ana@exemplo.com", "password": "errada-123456"}
    )
    assert resposta.status_code == 401
    assert resposta.json()["code"] == "invalid_credentials"
    assert "set-cookie" not in resposta.headers


def test_ca01_conta_nao_confirmada_responde_403() -> None:
    client = _client(AmbienteLogin(confirmar=False))
    resposta = client.post(
        "/v1/identity/sessions", json={"email": "ana@exemplo.com", "password": SENHA_BOA}
    )
    assert resposta.status_code == 403
    assert resposta.json()["code"] == "email_not_verified"


def test_ca06_sexta_tentativa_responde_429_com_retry_after(amb: AmbienteLogin) -> None:
    client = _client(amb)
    for _ in range(5):
        assert _entrar(client, senha="errada-123456") == 401

    resposta = client.post(
        "/v1/identity/sessions", json={"email": "ana@exemplo.com", "password": SENHA_BOA}
    )

    assert resposta.status_code == 429
    assert resposta.headers["retry-after"] == "30"
    assert resposta.json()["code"] == "too_many_login_attempts"
