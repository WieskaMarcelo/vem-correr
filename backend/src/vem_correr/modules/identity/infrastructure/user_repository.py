"""Repositório de usuários em PostgreSQL com SQLAlchemy Core (ADR-0004).

A conversão entre linhas e entidades é explícita (funções _to_row e _to_user).
Assim, as classes do domínio continuam sem nenhuma dependência do SQLAlchemy.
O repositório não abre nem confirma transações: quem chama controla a transação.
"""

from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import Connection, Row, delete, insert, select, update
from sqlalchemy.exc import IntegrityError

from vem_correr.modules.identity.domain.errors import EmailAlreadyRegisteredError
from vem_correr.modules.identity.domain.user import User, UserStatus
from vem_correr.modules.identity.domain.value_objects import (
    Consent,
    EmailAddress,
    LegalDocument,
    PersonName,
)
from vem_correr.modules.identity.infrastructure.tables import consents, users


class SqlAlchemyUserRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def get_by_email(self, email: EmailAddress) -> User | None:
        return self._get_one(users.c.email == email.value)

    def get_by_id(self, user_id: UUID) -> User | None:
        return self._get_one(users.c.id == user_id)

    def get_by_verification_token_hash(self, token_hash: str) -> User | None:
        return self._get_one(users.c.email_verification_token_hash == token_hash)

    def get_by_password_reset_token_hash(self, token_hash: str) -> User | None:
        return self._get_one(users.c.password_reset_token_hash == token_hash)

    def add(self, user: User) -> None:
        # O savepoint isola a falha: se o e-mail colidir, só este bloco é desfeito
        # e a transação de quem chamou continua utilizável.
        try:
            with self._conn.begin_nested():
                self._conn.execute(insert(users).values(**_to_row(user)))
                self._insert_consents(user)
        except IntegrityError as error:
            if _violated_constraint(error) == "uq_users_email":
                raise EmailAlreadyRegisteredError() from error
            raise

    def save(self, user: User) -> None:
        row = _to_row(user)
        del row["id"]
        self._conn.execute(update(users).where(users.c.id == user.id).values(**row))
        self._conn.execute(delete(consents).where(consents.c.user_id == user.id))
        self._insert_consents(user)

    def _insert_consents(self, user: User) -> None:
        if user.consents:
            self._conn.execute(
                insert(consents),
                [
                    {
                        "user_id": user.id,
                        "document": c.document.value,
                        "version": c.version,
                        "accepted_at": c.accepted_at,
                    }
                    for c in user.consents
                ],
            )

    def _get_one(self, condition: Any) -> User | None:
        row = self._conn.execute(select(users).where(condition)).one_or_none()
        if row is None:
            return None
        consent_rows = self._conn.execute(
            select(consents).where(consents.c.user_id == row.id).order_by(consents.c.id)
        ).all()
        return _to_user(row, consent_rows)


def _violated_constraint(error: IntegrityError) -> str | None:
    # Compara o nome exato da restrição informado pelo PostgreSQL. Procurar o nome
    # dentro da mensagem confundiria "uq_users_email" com
    # "uq_users_email_verification_token_hash".
    diag = getattr(error.orig, "diag", None)
    return getattr(diag, "constraint_name", None)


def _to_row(user: User) -> dict[str, Any]:
    return {
        "id": user.id,
        "name": user.name.value,
        "email": user.email.value,
        "password_hash": user.password_hash,
        "status": user.status.value,
        "created_at": user.created_at,
        "email_verification_token_hash": user.email_verification_token_hash,
        "email_verification_expires_at": user.email_verification_expires_at,
        "password_reset_token_hash": user.password_reset_token_hash,
        "password_reset_expires_at": user.password_reset_expires_at,
    }


def _to_user(row: Row[Any], consent_rows: Sequence[Row[Any]]) -> User:
    # Dados vindos do banco já foram validados na entrada; reconstruímos sem revalidar.
    return User(
        id=row.id,
        name=PersonName(row.name),
        email=EmailAddress(row.email),
        password_hash=row.password_hash,
        status=UserStatus(row.status),
        created_at=row.created_at,
        email_verification_token_hash=row.email_verification_token_hash,
        email_verification_expires_at=row.email_verification_expires_at,
        password_reset_token_hash=row.password_reset_token_hash,
        password_reset_expires_at=row.password_reset_expires_at,
        consents=[
            Consent(LegalDocument(c.document), c.version, c.accepted_at) for c in consent_rows
        ],
    )
