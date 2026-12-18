"""Infraestrutura dos testes de integração com PostgreSQL real (ADR-0004).

O banco de testes vem da variável TEST_DATABASE_URL. Os testes NÃO são pulados se
ela faltar: falham, para que um CI mal configurado nunca pareça verde.
Cada teste roda dentro de uma transação desfeita ao final, então nada persiste.
"""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, create_engine, text

from tests.identity.fakes import FakeBreachedPasswordChecker
from vem_correr.app import create_app
from vem_correr.db import APP_DB_ROLE, create_app_engine
from vem_correr.settings import BACKEND_DIR, Settings

DEFAULT_TEST_URL = "postgresql+psycopg://postgres@127.0.0.1:5432/vem_correr_test"


def _alembic_config(url: str) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    return config


@pytest.fixture(scope="session")
def database_url() -> str:
    return os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_URL)


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    config = _alembic_config(database_url)
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    eng = create_engine(database_url)
    yield eng
    eng.dispose()


@pytest.fixture
def connection(engine: Engine) -> Iterator[Connection]:
    with engine.connect() as conn:
        transaction = conn.begin()
        yield conn
        transaction.rollback()


@pytest.fixture(scope="session")
def app_engine(engine: Engine, database_url: str) -> Iterator[Engine]:
    """Engine como a aplicação usa: papel sem privilégios, sujeito à RLS (ADR-0006).

    Depende de `engine` para que as migrações já tenham criado o papel.
    """
    eng = create_app_engine(database_url)
    yield eng
    eng.dispose()


@pytest.fixture
def app_connection(engine: Engine) -> Iterator[Connection]:
    """Como `connection`, mas no papel da aplicação, para testar a RLS."""
    with engine.connect() as conn:
        transaction = conn.begin()
        conn.execute(text(f"SET LOCAL ROLE {APP_DB_ROLE}"))
        yield conn
        transaction.rollback()


# Fixtures dos fluxos ponta a ponta (app real + PostgreSQL + e-mail em arquivo).
@pytest.fixture
def limpo(engine: Engine) -> Iterator[None]:
    def limpar() -> None:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "TRUNCATE identity.memberships, identity.organizations,"
                    " identity.rate_limit_hits, identity.audit_events,"
                    " identity.sessions, identity.login_failures,"
                    " identity.consents, identity.users"
                )
            )

    limpar()
    yield
    limpar()


@pytest.fixture
def outbox(tmp_path: Path) -> Path:
    return tmp_path / "outbox"


@pytest.fixture
def client(app_engine: Engine, database_url: str, outbox: Path, limpo: None) -> TestClient:
    settings = Settings(
        database_url=database_url,
        email_backend="file",
        dev_outbox_dir=outbox,
        app_base_url="http://localhost:5173",
        terms_version="t-1",
        privacy_version="p-1",
    )
    app = create_app(
        settings,
        engine=app_engine,
        breached_passwords=FakeBreachedPasswordChecker({"1234567890"}),
    )
    return TestClient(app, base_url="https://testserver")
