"""Sessão de login guardada no servidor (ADR-0003, RNF-02).

O navegador recebe só um token aleatório e opaco no cookie; aqui fica o hash dele.
Apagar a sessão no servidor invalida o cookie na hora (RF-02, CA-21).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID, uuid4

# RNF-02: a sessão expira após 30 dias de inatividade.
SESSION_IDLE_TIMEOUT = timedelta(days=30)


@dataclass(eq=False, slots=True)
class Session:
    id: UUID
    user_id: UUID
    token_hash: str
    created_at: datetime
    last_seen_at: datetime
    # RF-07: a organização ativa fica no servidor; o navegador não escolhe o tenant.
    active_organization_id: UUID | None = None

    @classmethod
    def open(cls, *, user_id: UUID, token_hash: str, now: datetime) -> "Session":
        return cls(
            id=uuid4(), user_id=user_id, token_hash=token_hash, created_at=now, last_seen_at=now
        )

    def is_expired(self, now: datetime) -> bool:
        return now - self.last_seen_at > SESSION_IDLE_TIMEOUT

    def touch(self, now: datetime) -> None:
        self.last_seen_at = now
