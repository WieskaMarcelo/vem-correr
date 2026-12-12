"""As migrações sobem e descem sem erro e o esquema bate com o código (ADR-0004)."""

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine, inspect

from tests.integration.conftest import _alembic_config
from vem_correr.modules.identity.infrastructure.tables import metadata


def test_downgrade_e_upgrade_completos(engine: Engine, database_url: str) -> None:
    config = _alembic_config(database_url)
    command.downgrade(config, "base")
    assert "users" not in inspect(engine).get_table_names(schema="identity")
    command.upgrade(config, "head")
    assert {"users", "consents"} <= set(inspect(engine).get_table_names(schema="identity"))


def test_esquema_do_banco_corresponde_as_tabelas_do_codigo(engine: Engine) -> None:
    with engine.connect() as conn:
        context = MigrationContext.configure(conn, opts={"include_schemas": True})
        diferencas = [d for d in compare_metadata(context, metadata) if "identity" in repr(d)]
    assert diferencas == []
