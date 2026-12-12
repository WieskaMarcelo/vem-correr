"""Adaptador Pwned Passwords (RNF-01, CA-02, ADR-0004).

Nenhum teste acessa a internet: o transporte HTTP é simulado com httpx.MockTransport.
"""

import hashlib
import logging

import httpx
import pytest

from vem_correr.modules.identity.infrastructure.pwned_passwords import (
    PwnedPasswordsChecker,
)

SENHA = "corrida-longa-42"
SHA1 = hashlib.sha1(SENHA.encode()).hexdigest().upper()  # noqa: S324 (exigido pela API)
PREFIXO, SUFIXO = SHA1[:5], SHA1[5:]


def _checker(handler: httpx.MockTransport) -> PwnedPasswordsChecker:
    return PwnedPasswordsChecker(client=httpx.Client(transport=handler))


def test_envia_apenas_os_5_primeiros_caracteres_do_hash() -> None:
    pedidos: list[httpx.Request] = []

    def responder(request: httpx.Request) -> httpx.Response:
        pedidos.append(request)
        return httpx.Response(200, text="")

    _checker(httpx.MockTransport(responder)).is_breached(SENHA)

    assert len(pedidos) == 1
    assert pedidos[0].url.path == f"/range/{PREFIXO}"
    assert SENHA not in str(pedidos[0].url)
    assert SUFIXO not in str(pedidos[0].url)
    assert pedidos[0].headers["Add-Padding"] == "true"


def test_senha_presente_na_lista_e_vazada() -> None:
    corpo = f"0000000000000000000000000000000000A:3\n{SUFIXO}:42\n"
    transporte = httpx.MockTransport(lambda r: httpx.Response(200, text=corpo))
    assert _checker(transporte).is_breached(SENHA)


def test_linha_de_padding_com_contagem_zero_nao_conta_como_vazada() -> None:
    transporte = httpx.MockTransport(lambda r: httpx.Response(200, text=f"{SUFIXO}:0\n"))
    assert not _checker(transporte).is_breached(SENHA)


def test_senha_ausente_nao_e_vazada() -> None:
    transporte = httpx.MockTransport(
        lambda r: httpx.Response(200, text="0000000000000000000000000000000000A:3\n")
    )
    assert not _checker(transporte).is_breached(SENHA)


@pytest.mark.parametrize(
    "falha",
    [
        lambda r: httpx.Response(503, text="indisponível"),
        lambda r: (_ for _ in ()).throw(httpx.ConnectTimeout("timeout", request=r)),
    ],
)
def test_servico_fora_do_ar_falha_aberta_e_registra_log_sem_a_senha(
    falha: object, caplog: pytest.LogCaptureFixture
) -> None:
    transporte = httpx.MockTransport(falha)  # type: ignore[arg-type]
    with caplog.at_level(logging.WARNING):
        resultado = _checker(transporte).is_breached(SENHA)

    assert resultado is False
    assert "pwned_passwords_unavailable" in caplog.text
    assert SENHA not in caplog.text
    assert SHA1 not in caplog.text
