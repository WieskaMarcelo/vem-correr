"""Entrada só pela borda do Cloudflare, com o IP real (ADR-0009, RNF-03, RF-15)."""

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from vem_correr.modules.identity.interface.http import _client_ip
from vem_correr.proxy import CLIENT_IP_HEADER, SECRET_HEADER, TrustedProxyMiddleware

SEGREDO = "s" * 40


def _app(secret: str | None) -> TestClient:
    app = FastAPI()

    @app.get("/ip")
    def ip(request: Request) -> dict[str, str | None]:
        return {"ip": _client_ip(request)}

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    if secret:
        app.add_middleware(TrustedProxyMiddleware, secret=secret)
    return TestClient(app)


def test_sem_segredo_configurado_usa_o_ip_da_conexao() -> None:
    resposta = _app(None).get("/ip", headers={CLIENT_IP_HEADER: "203.0.113.9"})
    assert resposta.json() == {"ip": "testclient"}


@pytest.mark.parametrize("enviado", [None, "errado", SEGREDO[:-1]])
def test_pedido_sem_o_segredo_certo_e_recusado(enviado: str | None) -> None:
    headers = {SECRET_HEADER: enviado} if enviado else {}
    resposta = _app(SEGREDO).get("/ip", headers=headers)
    assert (resposta.status_code, resposta.json()["code"]) == (403, "forbidden")


def test_health_fica_aberto_para_a_checagem_do_fly() -> None:
    assert _app(SEGREDO).get("/health").json() == {"status": "ok"}


def test_com_o_segredo_usa_o_ip_enviado_pela_borda() -> None:
    resposta = _app(SEGREDO).get(
        "/ip", headers={SECRET_HEADER: SEGREDO, CLIENT_IP_HEADER: "2001:db8::1"}
    )
    assert resposta.json() == {"ip": "2001:db8::1"}


@pytest.mark.parametrize("invalido", ["", "nao-e-ip", "203.0.113.9, 10.0.0.1"])
def test_ip_invalido_cai_para_o_ip_da_conexao(invalido: str) -> None:
    resposta = _app(SEGREDO).get(
        "/ip", headers={SECRET_HEADER: SEGREDO, CLIENT_IP_HEADER: invalido}
    )
    assert resposta.json() == {"ip": "testclient"}
