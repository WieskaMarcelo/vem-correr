"""Configuração lida do ambiente. Segredos nunca ficam no código (RNF-06).

Variáveis obrigatórias faltando fazem a aplicação falhar ao iniciar, com mensagem
clara, em vez de rodar com valores inventados.
"""

import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _required(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Defina a variável de ambiente {name}.")
    return value


def database_url() -> str:
    return _required("DATABASE_URL")


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str
    email_backend: str
    dev_outbox_dir: Path
    app_base_url: str
    terms_version: str
    privacy_version: str

    @classmethod
    def from_env(cls) -> "Settings":
        email_backend = _required("EMAIL_BACKEND")
        if email_backend != "file":
            raise RuntimeError("EMAIL_BACKEND aceita apenas 'file' por enquanto.")
        return cls(
            database_url=database_url(),
            email_backend=email_backend,
            dev_outbox_dir=Path(os.environ.get("DEV_OUTBOX_DIR", BACKEND_DIR / ".dev-outbox")),
            app_base_url=_required("APP_BASE_URL"),
            terms_version=_required("LEGAL_TERMS_VERSION"),
            privacy_version=_required("LEGAL_PRIVACY_VERSION"),
        )
