"""Envio de e-mail para desenvolvimento (decisão de 2026-12-12: provedor real depois).

Grava cada e-mail como arquivo numa pasta local, em vez de enviá-lo. O link com o
token vai só para o arquivo, nunca para o log (RNF-05). Não usar em produção.
"""

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from vem_correr.modules.identity.domain.value_objects import EmailAddress

logger = logging.getLogger(__name__)


class FileOutboxEmailSender:
    def __init__(self, directory: Path, app_base_url: str) -> None:
        self._directory = directory
        self._base_url = app_base_url.rstrip("/")

    def send_verification(self, to: EmailAddress, name: str, raw_token: str) -> None:
        self._write(
            to,
            subject="Confirme seu e-mail no Vem Correr",
            body=(
                f"Olá, {name}! Para ativar sua conta, acesse: "
                f"{self._base_url}/confirmar-email?token={raw_token} "
                "O link vale por 24 horas."
            ),
            raw_token=raw_token,
            event="verification_email_written",
        )

    def send_password_reset(self, to: EmailAddress, name: str, raw_token: str) -> None:
        self._write(
            to,
            subject="Redefina sua senha no Vem Correr",
            body=(
                f"Olá, {name}! Para criar uma nova senha, acesse: "
                f"{self._base_url}/redefinir-senha?token={raw_token} "
                "O link vale por 1 hora e só pode ser usado uma vez. "
                "Se você não pediu a troca, ignore este e-mail: sua senha continua a mesma."
            ),
            raw_token=raw_token,
            event="password_reset_email_written",
        )

    def send_invitation(
        self, to: EmailAddress, *, organization_name: str, inviter_name: str, raw_token: str
    ) -> None:
        self._write(
            to,
            subject=f"Convite para {organization_name} no Vem Correr",
            body=(
                f"{inviter_name} convidou você para fazer parte de {organization_name} no "
                f"Vem Correr. Para aceitar, acesse: {self._base_url}/convite?token={raw_token} "
                "Entre com a conta deste e-mail; se ainda não tiver conta, crie uma e depois "
                "volte a este link. O convite vale por 7 dias e só pode ser usado uma vez."
            ),
            raw_token=raw_token,
            event="invitation_email_written",
        )

    def _write(
        self, to: EmailAddress, *, subject: str, body: str, raw_token: str, event: str
    ) -> None:
        self._directory.mkdir(parents=True, exist_ok=True)
        message = {
            "to": to.value,
            "subject": subject,
            "body": body,
            "token": raw_token,
            "created_at": datetime.now(UTC).isoformat(),
        }
        path = self._directory / f"{datetime.now(UTC):%Y%m%dT%H%M%S}-{uuid4().hex[:8]}.json"
        path.write_text(json.dumps(message, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info(event, extra={"outbox_file": path.name})
