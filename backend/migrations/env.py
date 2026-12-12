"""Ambiente do Alembic (ADR-0004).

A URL do banco vem de sqlalchemy.url (definida pelos testes) ou, se vazia, da
variável DATABASE_URL. Credenciais nunca ficam em arquivo versionado.
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from vem_correr.modules.identity.infrastructure.tables import metadata as identity_metadata
from vem_correr.settings import database_url

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# Cada módulo registra aqui os metadados das suas tabelas.
target_metadata = [identity_metadata]


def _url() -> str:
    return config.get_main_option("sqlalchemy.url") or database_url()


def run_migrations_offline() -> None:
    context.configure(
        url=_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        include_schemas=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata, include_schemas=True
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
