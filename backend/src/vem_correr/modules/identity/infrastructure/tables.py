"""Tabelas do módulo de identidade (ADR-0004).

Cada módulo tem seu próprio schema no PostgreSQL, e nenhum outro módulo acessa
estas tabelas diretamente (ADR-0001). Usuários ficam fora dos tenants (ADR-0002),
por isso estas tabelas não têm organization_id nem RLS.
"""

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    String,
    Table,
    Uuid,
)

SCHEMA = "identity"

# Convenção de nomes: restrições com nome previsível facilitam as migrações.
metadata = MetaData(
    schema=SCHEMA,
    naming_convention={
        "ix": "ix_%(table_name)s_%(column_0_name)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    },
)

users = Table(
    "users",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("name", String(200), nullable=False),
    Column("email", String(254), nullable=False, unique=True),
    Column("password_hash", String(255), nullable=False),
    Column("status", String(32), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("email_verification_token_hash", String(128), nullable=True, unique=True),
    Column("email_verification_expires_at", DateTime(timezone=True), nullable=True),
)

consents = Table(
    "consents",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column(
        "user_id",
        Uuid,
        ForeignKey(f"{SCHEMA}.users.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("document", String(64), nullable=False),
    Column("version", String(64), nullable=False),
    Column("accepted_at", DateTime(timezone=True), nullable=False),
    Index("ix_consents_user_id", "user_id"),
)
