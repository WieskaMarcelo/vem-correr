"""Limite de pedidos por IP nas rotas públicas (RNF-03).

Complementa o bloqueio por conta (5 falhas): aquele protege uma conta contra
adivinhação de senha; este impede que uma mesma origem use o sistema para mandar
muitos e-mails a alguém ou testar senhas em muitas contas.

Janela deslizante: conta os pedidos aceitos nos últimos N minutos. Pedidos recusados
não contam, para que quem espera o tempo indicado consiga voltar. Dois pedidos
simultâneos podem passar do limite em um ou dois; para este uso, é aceitável.
"""

import math
from datetime import timedelta
from enum import StrEnum

from vem_correr.modules.identity.application.ports import Clock, RequestLog
from vem_correr.modules.identity.domain.errors import TooManyRequestsError


class RateLimitBucket(StrEnum):
    # Cadastro, reenvio de confirmação e pedido de nova senha: rotas que enviam e-mail.
    ACCOUNT_EMAILS = "account_emails"
    LOGIN = "login"


# Propostos em 2026-12-18, aguardando confirmação do Marcelo: (pedidos aceitos, janela).
LIMITS: dict[RateLimitBucket, tuple[int, timedelta]] = {
    RateLimitBucket.ACCOUNT_EMAILS: (10, timedelta(minutes=15)),
    RateLimitBucket.LOGIN: (30, timedelta(minutes=15)),
}


class ThrottleRequests:
    def __init__(self, *, requests: RequestLog, clock: Clock) -> None:
        self._requests = requests
        self._clock = clock

    def execute(self, bucket: RateLimitBucket, ip: str | None) -> None:
        if ip is None:
            return
        limit, window = LIMITS[bucket]
        now = self._clock.now()
        recent = self._requests.recent(bucket.value, ip, since=now - window)
        if len(recent) >= limit:
            # Libera quando o pedido mais antigo que faz passar do limite sair da janela.
            frees_at = recent[len(recent) - limit] + window
            raise TooManyRequestsError(max(1, math.ceil((frees_at - now).total_seconds())))
        self._requests.add(bucket.value, ip, now, prune_before=now - window)
