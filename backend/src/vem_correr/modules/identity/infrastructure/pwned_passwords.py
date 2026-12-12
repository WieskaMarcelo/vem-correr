"""Verificação de senhas vazadas pela API Pwned Passwords (RNF-01, ADR-0004).

Usa anonimato-k: só os 5 primeiros caracteres do SHA-1 da senha saem do servidor.
A API devolve todos os sufixos com aquele prefixo, e a comparação é feita aqui.
O SHA-1 é exigido pelo protocolo da API; ele não é usado para guardar senhas.
"""

import hashlib
import logging

import httpx

logger = logging.getLogger(__name__)

_API_URL = "https://api.pwnedpasswords.com/range/"
_TIMEOUT_SECONDS = 3.0


class PwnedPasswordsChecker:
    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client or httpx.Client(
            timeout=_TIMEOUT_SECONDS, headers={"User-Agent": "vem-correr"}
        )

    def is_breached(self, raw_password: str) -> bool:
        digest = hashlib.sha1(raw_password.encode()).hexdigest().upper()  # noqa: S324
        prefix, suffix = digest[:5], digest[5:]
        try:
            # Add-Padding faz a API completar a resposta com linhas falsas (contagem 0),
            # para que o tamanho da resposta não revele nada sobre o prefixo.
            response = self._client.get(_API_URL + prefix, headers={"Add-Padding": "true"})
            response.raise_for_status()
        except httpx.HTTPError as error:
            # Falha aberta (ADR-0004): o cadastro não para se o serviço estiver fora.
            logger.warning(
                "pwned_passwords_unavailable", extra={"error_type": type(error).__name__}
            )
            return False
        for line in response.text.splitlines():
            candidate, _, count = line.partition(":")
            if candidate.strip() == suffix and count.strip() not in ("", "0"):
                return True
        return False
