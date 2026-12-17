"""Sessão no servidor e bloqueio progressivo de login (RF-02, RNF-02, RNF-03)."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from vem_correr.modules.identity.domain.login_throttle import (
    FAILURE_WINDOW,
    MAX_FAILURES,
    locked_until,
)
from vem_correr.modules.identity.domain.session import SESSION_IDLE_TIMEOUT, Session

AGORA = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)


def test_sessao_expira_apos_30_dias_sem_uso() -> None:
    assert timedelta(days=30) == SESSION_IDLE_TIMEOUT
    sessao = Session.open(user_id=uuid4(), token_hash="h", now=AGORA)
    assert not sessao.is_expired(AGORA + SESSION_IDLE_TIMEOUT)
    assert sessao.is_expired(AGORA + SESSION_IDLE_TIMEOUT + timedelta(seconds=1))


def test_uso_renova_a_inatividade() -> None:
    sessao = Session.open(user_id=uuid4(), token_hash="h", now=AGORA)
    depois = AGORA + timedelta(days=20)
    sessao.touch(depois)
    assert not sessao.is_expired(depois + timedelta(days=29))


def _falhas(quantidade: int, ultima: datetime) -> list[datetime]:
    return [ultima - timedelta(seconds=i) for i in range(quantidade)]


def test_limites_do_rnf03() -> None:
    assert MAX_FAILURES == 5
    assert timedelta(minutes=15) == FAILURE_WINDOW


def test_ate_4_falhas_nao_bloqueia() -> None:
    assert locked_until(_falhas(4, AGORA), now=AGORA) is None


def test_ca06_quinta_falha_bloqueia_a_sexta_tentativa_por_30_segundos() -> None:
    assert locked_until(_falhas(5, AGORA), now=AGORA) == AGORA + timedelta(seconds=30)


def test_atraso_dobra_a_cada_falha_extra() -> None:
    assert locked_until(_falhas(6, AGORA), now=AGORA) == AGORA + timedelta(seconds=60)
    assert locked_until(_falhas(7, AGORA), now=AGORA) == AGORA + timedelta(seconds=120)


def test_atraso_tem_teto_de_15_minutos() -> None:
    assert locked_until(_falhas(30, AGORA), now=AGORA) == AGORA + timedelta(minutes=15)


def test_bloqueio_termina_quando_o_atraso_passa() -> None:
    assert locked_until(_falhas(5, AGORA), now=AGORA + timedelta(seconds=31)) is None


def test_falhas_fora_da_janela_de_15_minutos_nao_contam() -> None:
    antigas = _falhas(5, AGORA - timedelta(minutes=16))
    assert locked_until(antigas, now=AGORA) is None
