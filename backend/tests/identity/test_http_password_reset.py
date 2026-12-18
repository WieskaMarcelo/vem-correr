"""Rotas HTTP da recuperação de senha (RF-03, RF-04; CA-03, CA-04, CA-05)."""

import pytest

from tests.identity.test_http_sessions import _client, _entrar
from tests.identity.test_login import AmbienteLogin
from tests.identity.test_register_user import SENHA_BOA, SENHA_VAZADA

NOVA = "outra frase longa para correr"
PEDIDO = "/v1/identity/password-resets"
TROCA = "/v1/identity/password-reset-confirmations"


@pytest.fixture
def amb() -> AmbienteLogin:
    return AmbienteLogin()


def test_ca03_pedido_tem_a_mesma_resposta_com_ou_sem_conta(amb: AmbienteLogin) -> None:
    client = _client(amb)

    existe = client.post(PEDIDO, json={"email": "ana@exemplo.com"})
    nao_existe = client.post(PEDIDO, json={"email": "ninguem@exemplo.com"})
    mal_formado = client.post(PEDIDO, json={"email": "xx"})

    assert existe.status_code == nao_existe.status_code == mal_formado.status_code == 202
    assert existe.json() == nao_existe.json() == mal_formado.json()
    assert len(amb.email.password_resets) == 1


def test_troca_de_senha_encerra_sessoes_e_permite_entrar_com_a_nova(amb: AmbienteLogin) -> None:
    client = _client(amb)
    _entrar(client)
    client.post(PEDIDO, json={"email": "ana@exemplo.com"})

    resposta = client.post(
        TROCA, json={"token": amb.email.password_resets[0].raw_token, "password": NOVA}
    )

    assert resposta.status_code == 200
    assert "senha" in resposta.json()["detail"].lower()
    assert client.get("/v1/identity/me").status_code == 401  # CA-05
    assert _entrar(client, SENHA_BOA) == 401
    assert _entrar(client, NOVA) == 200


def test_ca04_link_reutilizado_responde_400(amb: AmbienteLogin) -> None:
    client = _client(amb)
    client.post(PEDIDO, json={"email": "ana@exemplo.com"})
    token = amb.email.password_resets[0].raw_token
    client.post(TROCA, json={"token": token, "password": NOVA})

    resposta = client.post(TROCA, json={"token": token, "password": "mais uma frase longa"})

    assert resposta.status_code == 400
    assert resposta.json()["code"] == "invalid_password_reset_token"


def test_senha_fraca_ou_vazada_responde_422_com_codigo(amb: AmbienteLogin) -> None:
    client = _client(amb)
    client.post(PEDIDO, json={"email": "ana@exemplo.com"})
    token = amb.email.password_resets[0].raw_token

    fraca = client.post(TROCA, json={"token": token, "password": "curta"})
    vazada = client.post(TROCA, json={"token": token, "password": SENHA_VAZADA})

    assert (fraca.status_code, fraca.json()["code"]) == (422, "weak_password")
    assert (vazada.status_code, vazada.json()["code"]) == (422, "breached_password")


def test_rnf03_pedidos_demais_do_mesmo_ip_recebem_429(amb: AmbienteLogin) -> None:
    client = _client(amb)
    for _ in range(10):
        assert client.post(PEDIDO, json={"email": "ana@exemplo.com"}).status_code == 202

    resposta = client.post(PEDIDO, json={"email": "ana@exemplo.com"})

    assert resposta.status_code == 429
    assert resposta.json()["code"] == "too_many_requests"
    assert resposta.headers["Retry-After"] == str(15 * 60)
    assert len(amb.email.password_resets) == 10
