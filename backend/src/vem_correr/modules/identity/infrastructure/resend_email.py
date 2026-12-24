"""Envio real de e-mail pela API do Resend (ADR-0008).

Regras:
- O log nunca leva destinatário, link nem token (RNF-05): só o tipo da mensagem,
  o código de resposta e o id devolvido pelo Resend.
- Falha não derruba a requisição: pedir recuperação de senha precisa responder igual
  para quem tem e quem não tem conta, e uma falha só para quem tem revelaria a conta.
  A pessoa pode pedir o e-mail de novo. A falha fica no log como aviso.
- Uma nova tentativa em erro temporário (rede, 429 ou 5xx), com a mesma
  Idempotency-Key, para o Resend não mandar a mensagem duas vezes.
"""

import logging
from uuid import uuid4

import httpx

from vem_correr.modules.identity.domain.value_objects import EmailAddress
from vem_correr.modules.identity.infrastructure.email_messages import (
    EmailMessage,
    MessageComposer,
)

logger = logging.getLogger(__name__)

_API_URL = "https://api.resend.com/emails"
_TIMEOUT_SECONDS = 5.0
_ATTEMPTS = 2


def _is_temporary(status_code: int) -> bool:
    return status_code == 429 or status_code >= 500


class ResendEmailSender:
    def __init__(
        self,
        *,
        api_key: str,
        sender: str,
        app_base_url: str,
        client: httpx.Client | None = None,
    ) -> None:
        self._sender = sender
        self._compose = MessageComposer(app_base_url)
        self._client = client or httpx.Client(timeout=_TIMEOUT_SECONDS)
        self._headers = {"Authorization": f"Bearer {api_key}", "User-Agent": "vem-correr"}

    def send_verification(self, to: EmailAddress, name: str, raw_token: str) -> None:
        self._send(to, self._compose.verification(name, raw_token))

    def send_password_reset(self, to: EmailAddress, name: str, raw_token: str) -> None:
        self._send(to, self._compose.password_reset(name, raw_token))

    def send_invitation(
        self, to: EmailAddress, *, organization_name: str, inviter_name: str, raw_token: str
    ) -> None:
        self._send(
            to,
            self._compose.invitation(
                organization_name=organization_name,
                inviter_name=inviter_name,
                raw_token=raw_token,
            ),
        )

    def _send(self, to: EmailAddress, message: EmailMessage) -> None:
        payload = {
            "from": self._sender,
            "to": [to.value],
            "subject": message.subject,
            "text": message.body,
        }
        headers = {**self._headers, "Idempotency-Key": f"{message.kind}-{uuid4()}"}
        failure = ""
        for _ in range(_ATTEMPTS):
            try:
                response = self._client.post(_API_URL, json=payload, headers=headers)
            except httpx.HTTPError as error:
                failure = type(error).__name__
                continue
            if response.is_success:
                logger.info(
                    "email_sent",
                    extra={"email_kind": message.kind, "provider_id": _provider_id(response)},
                )
                return
            failure = str(response.status_code)
            if not _is_temporary(response.status_code):
                break
        logger.warning(
            "email_delivery_failed", extra={"email_kind": message.kind, "reason": failure}
        )


def _provider_id(response: httpx.Response) -> str | None:
    try:
        body = response.json()
    except ValueError:
        return None
    value = body.get("id") if isinstance(body, dict) else None
    return value if isinstance(value, str) else None
