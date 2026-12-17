"""Bloqueio progressivo de tentativas de login (RNF-03, CA-06).

Depois de 5 falhas em 15 minutos, a conta fica bloqueada por 30 segundos; cada
falha a mais dobra o tempo, até o teto de 15 minutos. Em vez de fazer o servidor
"dormir" (o que permitiria derrubá-lo com requisições paradas), a tentativa é
recusada na hora com o tempo de espera.
"""

from datetime import datetime, timedelta

MAX_FAILURES = 5
FAILURE_WINDOW = timedelta(minutes=15)
BASE_DELAY = timedelta(seconds=30)
MAX_DELAY = timedelta(minutes=15)


def locked_until(failures: list[datetime], *, now: datetime) -> datetime | None:
    recent = [f for f in failures if now - f <= FAILURE_WINDOW]
    if len(recent) < MAX_FAILURES:
        return None
    extra_failures = len(recent) - MAX_FAILURES
    delay = min(BASE_DELAY * 2**extra_failures, MAX_DELAY)
    until = max(recent) + delay
    return until if until > now else None
