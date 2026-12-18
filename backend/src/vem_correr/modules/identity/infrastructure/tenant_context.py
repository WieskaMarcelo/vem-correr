"""Contexto de tenant da transação, lido pelas políticas RLS (ADR-0002, ADR-0006).

Os valores valem só até o fim da transação (set_config com is_local = true), então
uma conexão devolvida ao pool nunca carrega o tenant de outra requisição.
"""

from uuid import UUID

from sqlalchemy import Connection, text


def set_active_organization(connection: Connection, organization_id: UUID) -> None:
    connection.execute(
        text("SELECT set_config('app.organization_id', :value, true)"),
        {"value": str(organization_id)},
    )


def set_current_user(connection: Connection, user_id: UUID) -> None:
    connection.execute(
        text("SELECT set_config('app.user_id', :value, true)"), {"value": str(user_id)}
    )
