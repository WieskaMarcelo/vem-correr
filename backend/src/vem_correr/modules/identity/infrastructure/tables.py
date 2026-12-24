"""Tabelas do módulo de identidade (ADR-0004).

Cada módulo tem seu próprio schema no PostgreSQL, e nenhum outro módulo acessa
estas tabelas diretamente (ADR-0001). Usuários e sessões ficam fora dos tenants
(ADR-0002), sem RLS. Organizações e vínculos ficam dentro, com RLS (ADR-0006): as
políticas estão na migração 0006, porque o SQLAlchemy não as descreve.
"""

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    String,
    Table,
    UniqueConstraint,
    Uuid,
    text,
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
    # RF-07: organização ativa da sessão, conferida contra os vínculos a cada uso.
    Column(
        "active_organization_id",
        Uuid,
        ForeignKey(f"{SCHEMA}.organizations.id", ondelete="SET NULL"),
        nullable=True,
    ),
    Index("ix_sessions_user_id", "user_id"),
)

# RF-06: o tenant. Com RLS (ADR-0006).
organizations = Table(
    "organizations",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("name", String(120), nullable=False),
    Column("status", String(32), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

# Vínculo pessoa-organização com papel. Com RLS (ADR-0006).
memberships = Table(
    "memberships",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "organization_id",
        Uuid,
        ForeignKey(f"{SCHEMA}.organizations.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column(
        "user_id",
        Uuid,
        ForeignKey(f"{SCHEMA}.users.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("role", String(16), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    CheckConstraint("role IN ('owner', 'coach', 'athlete')", name="ck_memberships_role"),
    UniqueConstraint("organization_id", "user_id", name="uq_memberships_organization_id"),
    Index("ix_memberships_user_id", "user_id"),
)

# RF-08: convites. Com RLS (ADR-0006); o convidado lê o convite do próprio e-mail.
# Só o hash do token é guardado (RNF-02). Um convite pendente por e-mail e organização.
invitations = Table(
    "invitations",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column(
        "organization_id",
        Uuid,
        ForeignKey(f"{SCHEMA}.organizations.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("email", String(254), nullable=False),
    Column("role", String(16), nullable=False),
    Column("token_hash", String(128), nullable=False, unique=True),
    Column("invited_by", Uuid, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("status", String(16), nullable=False),
    Column("accepted_by", Uuid, nullable=True),
    Column("finished_at", DateTime(timezone=True), nullable=True),
    CheckConstraint("role IN ('owner', 'coach', 'athlete')", name="ck_invitations_role"),
    CheckConstraint("status IN ('pending', 'accepted', 'cancelled')", name="ck_invitations_status"),
    Index("ix_invitations_organization_id_status", "organization_id", "status"),
    Index(
        "uq_invitations_pending_email",
        "organization_id",
        "email",
        unique=True,
        postgresql_where=text("status = 'pending'"),
    ),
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

# RF-15: registro só de inclusão. user_id fica nulo em falha de login de conta
# inexistente; o e-mail digitado não é guardado (minimização, LGPD).
# organization_id entra em uso com o RF-06. ip: até 45 caracteres cobre IPv6.
# Sem chave estrangeira para users, de propósito: (1) o evento é gravado em transação
# própria enquanto a requisição pode estar alterando o mesmo usuário, e a checagem da
# chave esperaria por essa transação (travamento encontrado nos testes); (2) a
# auditoria precisa sobreviver à exclusão da conta (RF-14), com o id como pseudônimo.
audit_events = Table(
    "audit_events",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("action", String(64), nullable=False),
    Column("occurred_at", DateTime(timezone=True), nullable=False),
    Column("user_id", Uuid, nullable=True),
    Column("organization_id", Uuid, nullable=True),
    Column("ip", String(45), nullable=True),
    Index("ix_audit_events_user_id_occurred_at", "user_id", "occurred_at"),
    Index("ix_audit_events_occurred_at", "occurred_at"),
    # RF-15: leitura pelo Owner, só da própria organização (RLS desde a 0008).
    Index("ix_audit_events_organization_id_occurred_at", "organization_id", "occurred_at"),
)

# RNF-03: pedidos aceitos por grupo de rotas e IP, numa janela deslizante. Linhas
# antigas são apagadas a cada novo pedido do mesmo IP, então a tabela fica pequena.
rate_limit_hits = Table(
    "rate_limit_hits",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("bucket", String(32), nullable=False),
    Column("client_key", String(45), nullable=False),
    Column("hit_at", DateTime(timezone=True), nullable=False),
    Index("ix_rate_limit_hits_bucket_client_key_hit_at", "bucket", "client_key", "hit_at"),
)
