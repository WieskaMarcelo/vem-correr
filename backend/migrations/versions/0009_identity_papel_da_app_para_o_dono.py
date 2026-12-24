"""identity: o usuário das migrações pode assumir o papel da API (ADR-0006, ADR-0009).

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-24

Em PostgreSQL gerenciado (Neon, no staging) o dono do banco não é superusuário. No
PostgreSQL 16, quem cria um papel com CREATEROLE recebe só a opção de administrá-lo,
sem poder assumi-lo com SET ROLE. A API conecta com esse mesmo usuário e faz
SET ROLE vem_correr_app, então falharia ao subir. Esta migração dá a ele a
participação no papel com a opção SET (sintaxe do PostgreSQL 16). Em banco local,
com superusuário, não muda nada.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT pg_has_role(current_user, 'vem_correr_app', 'SET') THEN
                EXECUTE format('GRANT vem_correr_app TO %I WITH SET TRUE', current_user);
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    # Revogar poderia derrubar a API em execução; a participação é inofensiva sozinha,
    # porque o RLS vale para o papel assumido, não para quem o assume.
    pass
