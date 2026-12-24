"""Envio de e-mail para desenvolvimento e testes.

Grava cada e-mail como arquivo numa pasta local, em vez de enviá-lo. O link com o
token vai só para o arquivo, nunca para o log (RNF-05). Não usar em produção: lá o
envio é pelo Resend (ADR-0008).
"""

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from vem_correr.modules.identity.domain.value_objects import EmailAddress
from vem_correr.modules.identity.infrastructure.email_messages import (
    EmailMessage,
    MessageComposer,
)

logger = logging.getLogger(__name__)


class FileOutboxEmailSender:
    def __init__(self, directory: Path, app_base_url: str) -> None:
        self._directory = directory
        self._compose = MessageComposer(app_base_url)

    def send_verification(self, to: EmailAddress, name: str, raw_token: str) -> None:
        self._write(to, self._compose.verification(name, raw_token), raw_token)

    def send_password_reset(self, to: EmailAddress, name: str, raw_token: str) -> None:
        self._write(to, self._compose.password_reset(name, raw_token), raw_token)

    def send_invitation(
        self, to: EmailAddress, *, organization_name: str, inviter_name: str, raw_token: str
    ) -> None:
        message = self._compose.invitation(
            organization_name=organization_name, inviter_name=inviter_name, raw_token=raw_token
        )
        self._write(to, message, raw_token)

    def _write(self, to: EmailAddress, message: EmailMessage, raw_token: str) -> None:
        self._directory.mkdir(parents=True, exist_ok=True)
        content = {
            "to": to.value,
            "subject": message.subject,
            "body": message.body,
            "token": raw_token,
            "created_at": datetime.now(UTC).isoformat(),
        }
        path = self._directory / f"{datetime.now(UTC):%Y%m%dT%H%M%S}-{uuid4().hex[:8]}.json"
        path.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info(f"{message.kind}_email_written", extra={"outbox_file": path.name})
