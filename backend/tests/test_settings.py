"""Configuração por variável de ambiente (RNF-06: segredos fora do código)."""

import pytest

from vem_correr.settings import database_url


def test_database_url_vem_do_ambiente(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://app@db/vem_correr")
    assert database_url() == "postgresql+psycopg://app@db/vem_correr"


def test_sem_database_url_falha_com_mensagem_clara(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        database_url()
