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
    # RF-03: só o hash do link de redefinição, nunca o token puro (RNF-02).
    Column("password_reset_token_hash", String(128), nullable=True, unique=True),
    Column("password_reset_expires_at", DateTime(timezone=True), nullable=True),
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

sessions = Table(
    "sessions",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "user_id",
        Uuid,
        ForeignKey(f"{SCHEMA}.users.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("token_hash", String(128), nullable=False, unique=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("last_seen_at", DateTime(timezone=True), nullable=False),
    Index("ix_sessions_user_id", "user_id"),
)

# Falhas de login por conta (e-mail normalizado), existindo a conta ou não (RNF-03).
# Por isso não há chave estrangeira para users.
login_failures = Table(
    "login_failures",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("account_key", String(1000), nullable=False),
    Column("failed_at", DateTime(timezone=True), nullable=False),
    Index("ix_login_failures_account_key_failed_at", "account_key", "failed_at"),
)
