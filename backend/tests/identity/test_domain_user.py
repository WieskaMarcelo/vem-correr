"""Entidade User: ciclo de vida da conta (RF-01)."""

from datetime import UTC, datetime, timedelta

import pytest

from vem_correr.modules.identity.domain.errors import (
    ExpiredVerificationTokenError,
    InvalidVerificationTokenError,
)
from vem_correr.modules.identity.domain.user import (
    VERIFICATION_TOKEN_TTL,
    User,
    UserStatus,
)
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
    usuario.verify_email("token-hash", now=AGORA)
    assert usuario.status is UserStatus.ACTIVE
    assert usuario.email_verification_token_hash is None


def test_verificar_com_token_errado_e_recusado() -> None:
    usuario = _novo_usuario()
    with pytest.raises(InvalidVerificationTokenError):
        usuario.verify_email("outro-hash", now=AGORA)
    assert usuario.status is UserStatus.PENDING_VERIFICATION


def test_token_nao_pode_ser_usado_duas_vezes() -> None:
    usuario = _novo_usuario()
    usuario.verify_email("token-hash", now=AGORA)
    with pytest.raises(InvalidVerificationTokenError):
        usuario.verify_email("token-hash", now=AGORA)


def test_usuarios_sao_iguais_pela_identidade_e_nao_pelo_conteudo() -> None:
    a = _novo_usuario()
    b = _novo_usuario()
    assert a != b
    assert a == a
    assert len({a, a, b}) == 2


def test_link_de_confirmacao_vale_24_horas() -> None:
    assert timedelta(hours=24) == VERIFICATION_TOKEN_TTL
    assert _novo_usuario().email_verification_expires_at == AGORA + VERIFICATION_TOKEN_TTL


def test_link_ainda_vale_no_ultimo_instante() -> None:
    usuario = _novo_usuario()
    usuario.verify_email("token-hash", now=AGORA + VERIFICATION_TOKEN_TTL)
    assert usuario.status is UserStatus.ACTIVE


def test_link_vencido_e_recusado() -> None:
    usuario = _novo_usuario()
    with pytest.raises(ExpiredVerificationTokenError):
        usuario.verify_email(
            "token-hash", now=AGORA + VERIFICATION_TOKEN_TTL + timedelta(seconds=1)
        )
    assert usuario.status is UserStatus.PENDING_VERIFICATION


def test_novo_token_substitui_o_anterior_e_renova_a_validade() -> None:
    usuario = _novo_usuario()
    depois = AGORA + timedelta(hours=30)
    usuario.issue_verification_token("novo-hash", now=depois)
    assert usuario.email_verification_expires_at == depois + VERIFICATION_TOKEN_TTL
    with pytest.raises(InvalidVerificationTokenError):
        usuario.verify_email("token-hash", now=depois)
    usuario.verify_email("novo-hash", now=depois)
    assert usuario.status is UserStatus.ACTIVE
