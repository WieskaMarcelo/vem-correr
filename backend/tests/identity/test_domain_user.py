"""Entidade User: ciclo de vida da conta (RF-01)."""

from datetime import UTC, datetime

import pytest

from vem_correr.modules.identity.domain.errors import InvalidVerificationTokenError
from vem_correr.modules.identity.domain.user import User, UserStatus
from vem_correr.modules.identity.domain.value_objects import (
    Consent,
    EmailAddress,
    LegalDocument,
    PersonName,
)

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


def _novo_usuario() -> User:
    return User.register(
        name=PersonName.parse("Ana"),
        email=EmailAddress.parse("ana@exemplo.com"),
        password_hash="hash",
        verification_token_hash="token-hash",
        consents=[Consent(LegalDocument.TERMS_OF_USE, "v1", AGORA)],
        now=AGORA,
    )


def test_usuario_novo_fica_pendente_de_verificacao() -> None:
    usuario = _novo_usuario()
    assert usuario.status is UserStatus.PENDING_VERIFICATION
    assert usuario.created_at == AGORA


def test_verificar_com_token_correto_ativa_e_invalida_o_token() -> None:
    usuario = _novo_usuario()
    usuario.verify_email("token-hash")
    assert usuario.status is UserStatus.ACTIVE
    assert usuario.email_verification_token_hash is None


def test_verificar_com_token_errado_e_recusado() -> None:
    usuario = _novo_usuario()
    with pytest.raises(InvalidVerificationTokenError):
        usuario.verify_email("outro-hash")
    assert usuario.status is UserStatus.PENDING_VERIFICATION


def test_token_nao_pode_ser_usado_duas_vezes() -> None:
    usuario = _novo_usuario()
    usuario.verify_email("token-hash")
    with pytest.raises(InvalidVerificationTokenError):
        usuario.verify_email("token-hash")


def test_usuarios_sao_iguais_pela_identidade_e_nao_pelo_conteudo() -> None:
    a = _novo_usuario()
    b = _novo_usuario()
    assert a != b
    assert a == a
    assert len({a, a, b}) == 2
