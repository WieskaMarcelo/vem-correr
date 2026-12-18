"""Conexão da aplicação com o PostgreSQL (ADR-0002, ADR-0006).

A aplicação nunca opera como dona das tabelas nem como superusuário, porque esses
papéis ignoram a RLS. Cada conexão nova assume o papel `vem_correr_app`, criado
pela migração 0006, que só tem os privilégios de que a aplicação precisa.
"""

from typing import Any

from sqlalchemy import Engine, create_engine, event

APP_DB_ROLE = "vem_correr_app"


def create_app_engine(database_url: str) -> Engine:
    engine = create_engine(database_url, pool_pre_ping=True)

    @event.listens_for(engine, "connect")
    def _assume_app_role(dbapi_connection: Any, _record: Any) -> None:
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute(f"SET ROLE {APP_DB_ROLE}")
        finally:
            cursor.close()
        # Confirma já: um SET dentro de transação desfeita voltaria ao papel anterior.
        dbapi_connection.commit()

    return engine
