"""Envio pelo Resend (ADR-0008, RNF-05). Sem rede: a API é simulada."""

import json
import logging
from pathlib import Path

import httpx
import pytest

from vem_correr.app import build_email_sender
from vem_correr.modules.identity.domain.value_objects import EmailAddress
from vem_correr.modules.identity.infrastructure.email import FileOutboxEmailSender
from vem_correr.modules.identity.infrastructure.resend_email import ResendEmailSender
from vem_correr.settings import Settings

PARA = EmailAddress.parse("bia@exemplo.com")
TOKEN = "token-secreto-123"
LOGGER = "vem_correr.modules.identity.infrastructure.resend_email"


def _nossos(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    """Só os registros do adaptador (o httpx também registra a URL do pedido)."""
    return [r for r in caplog.records if r.name == LOGGER]


class ApiFalsa:
    def __init__(self, *respostas: httpx.Response | Exception) -> None:
        self.respostas = list(respostas)
        self.pedidos: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.pedidos.append(request)
        resposta = self.respostas.pop(0)
        if isinstance(resposta, Exception):
            raise resposta
        return resposta


def _sender(api: ApiFalsa) -> ResendEmailSender:
    return ResendEmailSender(
        api_key="re_chave",
        sender="Vem Correr <nao-responda@exemplo.com>",
        app_base_url="https://app.exemplo.com/",
        client=httpx.Client(transport=httpx.MockTransport(api)),
    )


def test_envia_convite_com_chave_remetente_e_link(caplog: pytest.LogCaptureFixture) -> None:
    api = ApiFalsa(httpx.Response(200, json={"id": "re-123"}))
    caplog.set_level(logging.INFO)

    _sender(api).send_invitation(
        PARA, organization_name="Pace Certo", inviter_name="Ana", raw_token=TOKEN
    )

    [pedido] = api.pedidos
    corpo = json.loads(pedido.content)
    assert (pedido.method, str(pedido.url)) == ("POST", "https://api.resend.com/emails")
    assert pedido.headers["Authorization"] == "Bearer re_chave"
    assert pedido.headers["Idempotency-Key"].startswith("invitation-")
    assert corpo["from"] == "Vem Correr <nao-responda@exemplo.com>"
    assert corpo["to"] == ["bia@exemplo.com"]
    assert corpo["subject"] == "Convite para Pace Certo no Vem Correr"
    assert f"https://app.exemplo.com/convite?token={TOKEN}" in corpo["text"]
    [registro] = _nossos(caplog)
    assert (registro.message, registro.provider_id) == ("email_sent", "re-123")  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("metodo", "caminho"),
    [("send_verification", "/confirmar-email"), ("send_password_reset", "/redefinir-senha")],
)
def test_envia_confirmacao_e_recuperacao(metodo: str, caminho: str) -> None:
    api = ApiFalsa(httpx.Response(200, json={"id": "x"}))

    getattr(_sender(api), metodo)(PARA, "Bia", TOKEN)

    corpo = json.loads(api.pedidos[0].content)
    assert f"https://app.exemplo.com{caminho}?token={TOKEN}" in corpo["text"]


@pytest.mark.parametrize(
    "temporaria", [httpx.Response(503), httpx.Response(429), httpx.ConnectError("caiu")]
)
def test_tenta_de_novo_com_a_mesma_chave_de_idempotencia(
    temporaria: httpx.Response | Exception,
) -> None:
    api = ApiFalsa(temporaria, httpx.Response(200, json={"id": "re-2"}))

    _sender(api).send_password_reset(PARA, "Bia", TOKEN)

    primeiro, segundo = api.pedidos
    assert primeiro.headers["Idempotency-Key"] == segundo.headers["Idempotency-Key"]


def test_erro_definitivo_nao_repete_nao_levanta_e_nao_vaza_dados(
    caplog: pytest.LogCaptureFixture,
) -> None:
    api = ApiFalsa(httpx.Response(422, json={"message": "invalid from"}))
    caplog.set_level(logging.INFO)

    _sender(api).send_password_reset(PARA, "Bia", TOKEN)  # não levanta

    assert len(api.pedidos) == 1
    [registro] = _nossos(caplog)
    assert (registro.levelname, registro.message) == ("WARNING", "email_delivery_failed")
    assert registro.reason == "422"  # type: ignore[attr-defined]
    texto = json.dumps(vars(registro), default=str)
    for segredo in (TOKEN, "bia@exemplo.com", "re_chave"):
        assert segredo not in texto


def test_desiste_depois_de_duas_falhas_temporarias(caplog: pytest.LogCaptureFixture) -> None:
    api = ApiFalsa(httpx.ReadTimeout("lento"), httpx.Response(500, text="erro"))

    _sender(api).send_verification(PARA, "Bia", TOKEN)

    assert len(api.pedidos) == 2
    assert _nossos(caplog)[-1].reason == "500"  # type: ignore[attr-defined]


def test_resposta_sem_id_ainda_conta_como_enviada(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    _sender(ApiFalsa(httpx.Response(200, text="ok"))).send_verification(PARA, "Bia", TOKEN)
    assert _nossos(caplog)[-1].provider_id is None  # type: ignore[attr-defined]


def _settings(backend: str, **extra: str) -> Settings:
    return Settings(
        database_url="postgresql+psycopg://x@y/z",
        email_backend=backend,
        dev_outbox_dir=Path("saida"),
        app_base_url="https://app.exemplo.com",
        terms_version="t-1",
        privacy_version="p-1",
        **extra,
    )


def test_escolhe_o_meio_de_envio_pela_configuracao() -> None:
    assert isinstance(build_email_sender(_settings("file")), FileOutboxEmailSender)
    resend = _settings("resend", resend_api_key="re_x", email_from="a@exemplo.com")
    assert isinstance(build_email_sender(resend), ResendEmailSender)
    with pytest.raises(RuntimeError, match="RESEND_API_KEY"):
        build_email_sender(_settings("resend"))
