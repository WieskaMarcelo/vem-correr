"""Repositório de usuários em PostgreSQL (RF-01, RF-12, RNF-01, RNF-02)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Connection, text
from sqlalchemy.exc import IntegrityError

from vem_correr.modules.identity.domain.errors import EmailAlreadyRegisteredError
from vem_correr.modules.identity.domain.user import User, UserStatus
from vem_correr.modules.identity.domain.value_objects import (
    Consent,
    EmailAddress,
    LegalDocument,
    PersonName,
)
from vem_correr.modules.identity.infrastructure.user_repository import (
    SqlAlchemyUserRepository,
)

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


def _usuario(email: str = "ana@exemplo.com", token: str = "token-hash") -> User:
    return User.register(
        name=PersonName.parse("Ana Silva"),
        email=EmailAddress.parse(email),
        password_hash="$argon2id$falso",
        verification_token_hash=token,
        consents=[
            Consent(LegalDocument.TERMS_OF_USE, "2026-12-01", AGORA),
            Consent(LegalDocument.PRIVACY_POLICY, "2026-12-01", AGORA),
        ],
        now=AGORA,
    )


def test_grava_e_le_usuario_com_consentimentos(connection: Connection) -> None:
    repo = SqlAlchemyUserRepository(connection)
    original = _usuario()
    repo.add(original)

    lido = repo.get_by_email(EmailAddress.parse("ana@exemplo.com"))

    assert lido is not None
    assert lido.id == original.id
    assert lido.name == original.name
    assert lido.email == original.email
    assert lido.password_hash == original.password_hash
    assert lido.status is UserStatus.PENDING_VERIFICATION
    assert lido.created_at == AGORA
    assert lido.email_verification_token_hash == "token-hash"
    assert lido.email_verification_expires_at == AGORA + timedelta(hours=24)
    assert set(lido.consents) == set(original.consents)


def test_busca_por_hash_do_token(connection: Connection) -> None:
    repo = SqlAlchemyUserRepository(connection)
    repo.add(_usuario())

    assert repo.get_by_verification_token_hash("token-hash") is not None
    assert repo.get_by_verification_token_hash("outro") is None


def test_email_inexistente_retorna_none(connection: Connection) -> None:
    repo = SqlAlchemyUserRepository(connection)
    assert repo.get_by_email(EmailAddress.parse("ninguem@exemplo.com")) is None


def test_email_duplicado_e_recusado_pelo_banco(connection: Connection) -> None:
    repo = SqlAlchemyUserRepository(connection)
    repo.add(_usuario(token="t1"))

    with pytest.raises(EmailAlreadyRegisteredError):
        repo.add(_usuario(token="t2"))

    # Depois da colisão a transação continua utilizável (savepoint desfeito).
    assert repo.get_by_email(EmailAddress.parse("ana@exemplo.com")) is not None


def test_salvar_persiste_a_confirmacao(connection: Connection) -> None:
    repo = SqlAlchemyUserRepository(connection)
    usuario = _usuario()
    repo.add(usuario)
    usuario.verify_email("token-hash", now=AGORA)

    repo.save(usuario)

    lido = repo.get_by_email(usuario.email)
    assert lido is not None
    assert lido.status is UserStatus.ACTIVE
    assert lido.email_verification_token_hash is None
    assert lido.email_verification_expires_at is None


def test_banco_guarda_hash_e_nunca_a_senha_ou_o_token_puros(connection: Connection) -> None:
    repo = SqlAlchemyUserRepository(connection)
    repo.add(_usuario())

    linha = connection.execute(
        text("select password_hash, email_verification_token_hash from identity.users")
    ).one()

    assert linha.password_hash.startswith("$argon2id$")
    assert linha.email_verification_token_hash == "token-hash"


def test_outras_violacoes_de_integridade_nao_viram_email_duplicado(
    connection: Connection,
) -> None:
    repo = SqlAlchemyUserRepository(connection)
    repo.add(_usuario(email="ana@exemplo.com", token="mesmo-token"))

    with pytest.raises(IntegrityError):
        repo.add(_usuario(email="bia@exemplo.com", token="mesmo-token"))


def test_link_de_redefinicao_persistido_e_buscado_pelo_hash(connection: Connection) -> None:
    repo = SqlAlchemyUserRepository(connection)
    usuario = _usuario()
    repo.add(usuario)
    usuario.issue_password_reset_token("reset-hash", now=AGORA)
    repo.save(usuario)

    lido = repo.get_by_password_reset_token_hash("reset-hash")

    assert lido is not None
    assert lido.id == usuario.id
    assert lido.password_reset_expires_at == AGORA + timedelta(hours=1)
    assert repo.get_by_password_reset_token_hash("outro-hash") is None
