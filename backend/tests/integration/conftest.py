"""Infraestrutura dos testes de integração com PostgreSQL real (ADR-0004).

O banco de testes vem da variável TEST_DATABASE_URL. Os testes NÃO são pulados se
ela faltar: falham, para que um CI mal configurado nunca pareça verde.
Cada teste roda dentro de uma transação desfeita ao final, então nada persiste.
`engine` conecta como dono (migrações e limpeza); `app_engine`, como a API (ADR-0006).
"""

import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, Engine, create_engine

from vem_correr.db import create_app_engine
from vem_correr.settings import BACKEND_DIR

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


@pytest.fixture(scope="session")
def app_engine(engine: Engine, database_url: str) -> Iterator[Engine]:
    """Conexões como a API faz: com o papel sem privilégios, sujeito ao RLS (ADR-0006).

    Depende de `engine` para que as migrações (que criam o papel) já tenham rodado.
    """
    eng = create_app_engine(database_url)
    yield eng
    eng.dispose()


@pytest.fixture
def connection(app_engine: Engine) -> Iterator[Connection]:
    """Os repositórios são testados com o mesmo papel da API, então as permissões
    (GRANT) e o RLS valem aqui também."""
    with app_engine.connect() as conn:
        transaction = conn.begin()
        yield conn
        transaction.rollback()
