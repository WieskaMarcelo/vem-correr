"""Contagem de pedidos por IP em PostgreSQL (RNF-03)."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import Connection, func, select

from vem_correr.modules.identity.infrastructure.request_log import SqlAlchemyRequestLog
from vem_correr.modules.identity.infrastructure.tables import rate_limit_hits

AGORA = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
IP = "198.51.100.9"


def test_conta_por_grupo_e_ip_e_apaga_o_que_saiu_da_janela(connection: Connection) -> None:
    log = SqlAlchemyRequestLog(connection)
    velho = AGORA - timedelta(minutes=20)
    log.add("login", IP, velho, prune_before=velho - timedelta(minutes=15))
    log.add("login", IP, AGORA - timedelta(minutes=1), prune_before=AGORA - timedelta(minutes=16))
    log.add("login", "198.51.100.10", AGORA, prune_before=AGORA - timedelta(minutes=15))
    log.add("account_emails", IP, AGORA, prune_before=AGORA - timedelta(minutes=15))

    assert log.recent("login", IP, since=AGORA - timedelta(minutes=15)) == [
        AGORA - timedelta(minutes=1)
    ]

    log.add("login", IP, AGORA, prune_before=AGORA - timedelta(minutes=15))
    total = connection.execute(
        select(func.count()).select_from(rate_limit_hits).where(rate_limit_hits.c.client_key == IP)
    ).scalar_one()
    assert total == 3  # o pedido de 20 minutos atrás foi apagado
