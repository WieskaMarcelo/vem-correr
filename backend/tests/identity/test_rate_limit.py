"""Limite de pedidos por IP nas rotas públicas (RNF-03)."""

from datetime import timedelta

import pytest

from tests.identity.fakes import FixedClock, InMemoryRequestLog
from vem_correr.modules.identity.application.rate_limit import (
    LIMITS,
    RateLimitBucket,
    ThrottleRequests,
)
from vem_correr.modules.identity.domain.errors import TooManyRequestsError

IP = "198.51.100.9"


def _throttle(log: InMemoryRequestLog, clock: FixedClock) -> ThrottleRequests:
    return ThrottleRequests(requests=log, clock=clock)


def test_limites_aceitos() -> None:
    assert LIMITS[RateLimitBucket.ACCOUNT_EMAILS] == (10, timedelta(minutes=15))
    assert LIMITS[RateLimitBucket.LOGIN] == (30, timedelta(minutes=15))


def test_bloqueia_depois_do_limite_e_informa_a_espera() -> None:
    log, clock = InMemoryRequestLog(), FixedClock()
    for _ in range(10):
        _throttle(log, clock).execute(RateLimitBucket.ACCOUNT_EMAILS, IP)

    with pytest.raises(TooManyRequestsError) as erro:
        _throttle(log, clock).execute(RateLimitBucket.ACCOUNT_EMAILS, IP)

    assert erro.value.retry_after_seconds == 15 * 60


def test_pedido_recusado_nao_conta_e_a_janela_desliza() -> None:
    log, inicio = InMemoryRequestLog(), FixedClock()
    for minuto in range(10):
        _throttle(log, FixedClock(inicio.now() + timedelta(minutes=minuto))).execute(
            RateLimitBucket.ACCOUNT_EMAILS, IP
        )
    depois = FixedClock(inicio.now() + timedelta(minutes=14))
    with pytest.raises(TooManyRequestsError) as erro:
        _throttle(log, depois).execute(RateLimitBucket.ACCOUNT_EMAILS, IP)
    assert erro.value.retry_after_seconds == 60  # o primeiro pedido sai da janela em 1 min

    _throttle(log, FixedClock(inicio.now() + timedelta(minutes=15))).execute(
        RateLimitBucket.ACCOUNT_EMAILS, IP
    )


def test_ips_e_grupos_sao_contados_separadamente() -> None:
    log, clock = InMemoryRequestLog(), FixedClock()
    for _ in range(10):
        _throttle(log, clock).execute(RateLimitBucket.ACCOUNT_EMAILS, IP)

    _throttle(log, clock).execute(RateLimitBucket.ACCOUNT_EMAILS, "198.51.100.10")
    _throttle(log, clock).execute(RateLimitBucket.LOGIN, IP)


def test_sem_ip_conhecido_nao_limita() -> None:
    log, clock = InMemoryRequestLog(), FixedClock()
    for _ in range(50):
        _throttle(log, clock).execute(RateLimitBucket.ACCOUNT_EMAILS, None)
    assert log.hits == {}


@pytest.mark.parametrize(
    ("segundos", "texto"),
    [
        (1, "1 segundo"),
        (45, "45 segundos"),
        (60, "1 minuto"),
        (61, "2 minutos"),
        (900, "15 minutos"),
    ],
)
def test_mensagem_diz_a_espera_em_linguagem_simples(segundos: int, texto: str) -> None:
    assert f"tente de novo em {texto}." in str(TooManyRequestsError(segundos))
