"""Configuração lida do ambiente. Segredos nunca ficam no código (RNF-06)."""

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]


def database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("Defina a variável de ambiente DATABASE_URL.")
    return url
