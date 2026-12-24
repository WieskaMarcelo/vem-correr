"""Configuração por variável de ambiente (RNF-06: segredos fora do código)."""

import pytest

from vem_correr.settings import Settings, database_url


def test_database_url_vem_do_ambiente(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://app@db/vem_correr")
    assert database_url() == "postgresql+psycopg://app@db/vem_correr"


def test_sem_database_url_falha_com_mensagem_clara(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        database_url()


def _env_completo(monkeypatch: pytest.MonkeyPatch) -> None:
    for nome, valor in {
        "DATABASE_URL": "postgresql+psycopg://app@db/vem_correr",
        "EMAIL_BACKEND": "file",
        "APP_BASE_URL": "http://localhost:5173",
        "LEGAL_TERMS_VERSION": "t-1",
        "LEGAL_PRIVACY_VERSION": "p-1",
    }.items():
        monkeypatch.setenv(nome, valor)


def test_settings_completas_vem_do_ambiente(monkeypatch: pytest.MonkeyPatch) -> None:
    _env_completo(monkeypatch)
    monkeypatch.setenv("DEV_OUTBOX_DIR", "saida/outbox-teste")
    settings = Settings.from_env()
    assert settings.terms_version == "t-1"
    assert str(settings.dev_outbox_dir) == "saida/outbox-teste"


def test_backend_de_email_desconhecido_e_recusado(monkeypatch: pytest.MonkeyPatch) -> None:
    _env_completo(monkeypatch)
    monkeypatch.setenv("EMAIL_BACKEND", "smtp")
    with pytest.raises(RuntimeError, match="EMAIL_BACKEND"):
        Settings.from_env()


def test_resend_exige_chave_e_remetente(monkeypatch: pytest.MonkeyPatch) -> None:
    _env_completo(monkeypatch)
    monkeypatch.setenv("EMAIL_BACKEND", "resend")
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="RESEND_API_KEY"):
        Settings.from_env()

    monkeypatch.setenv("RESEND_API_KEY", "re_teste")
    monkeypatch.delenv("EMAIL_FROM", raising=False)
    with pytest.raises(RuntimeError, match="EMAIL_FROM"):
        Settings.from_env()

    monkeypatch.setenv("EMAIL_FROM", "Vem Correr <nao-responda@exemplo.com>")
    settings = Settings.from_env()
    assert (settings.resend_api_key, settings.email_from) == (
        "re_teste",
        "Vem Correr <nao-responda@exemplo.com>",
    )


def test_arquivo_nao_le_chave_do_resend(monkeypatch: pytest.MonkeyPatch) -> None:
    _env_completo(monkeypatch)
    monkeypatch.setenv("RESEND_API_KEY", "re_teste")
    assert Settings.from_env().resend_api_key is None
