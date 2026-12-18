"""Conexão da aplicação com o banco, sempre com o papel sem privilégios (ADR-0006).

Superusuário, papel com BYPASSRLS e dono da tabela ignoram o RLS. Por isso a API
assume o papel `vem_correr_app` em toda conexão nova e, ao iniciar, confere que o
papel efetivo não tem nenhum desses poderes. Se tiver, a aplicação não sobe:
é melhor falhar alto do que rodar com o isolamento desligado (RNF-04).
"""

from typing import Any

from sqlalchemy import Engine, create_engine, event, text

APP_ROLE = "vem_correr_app"


def create_app_engine(url: str, **kwargs: Any) -> Engine:
    engine = create_engine(url, **kwargs)

    @event.listens_for(engine, "connect")
    def _assume_app_role(dbapi_connection: Any, _record: Any) -> None:
        with dbapi_connection.cursor() as cursor:
            cursor.execute(f"SET ROLE {APP_ROLE}")
        # psycopg abre transação implícita; confirma para o SET ROLE valer na sessão.
        dbapi_connection.commit()

    return engine


def assert_unprivileged(engine: Engine) -> None:
    """Interrompe a inicialização se o papel efetivo puder ignorar o RLS."""
    with engine.connect() as conn:
        row = conn.execute(
            text(
                """
                SELECT r.rolname, r.rolsuper, r.rolbypassrls,
                       EXISTS (
                           SELECT 1 FROM pg_tables t
                           WHERE t.schemaname = 'identity' AND t.tableowner = r.rolname
                       ) AS owns_tables
                FROM pg_roles r WHERE r.rolname = current_user
                """
            )
        ).one()
    if row.rolsuper or row.rolbypassrls or row.owns_tables:
        raise RuntimeError(
            f"O papel de banco '{row.rolname}' ignora o RLS (superusuário, BYPASSRLS ou dono "
            f"das tabelas). A API precisa rodar como '{APP_ROLE}' (ADR-0006)."
        )
