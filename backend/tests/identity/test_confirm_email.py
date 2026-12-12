"""Caso de uso ConfirmEmail (RF-01: a conta só é ativada após confirmar o e-mail)."""

from datetime import timedelta

import pytest

from tests.identity.fakes import FakeTokenService, FixedClock, InMemoryUserRepository
from tests.identity.test_register_user import Ambiente, _comando
from vem_correr.modules.identity.application.confirm_email import ConfirmEmail
from vem_correr.modules.identity.domain.errors import (
    ExpiredVerificationTokenError,
    InvalidVerificationTokenError,
)
from vem_correr.modules.identity.domain.user import UserStatus
from vem_correr.modules.identity.domain.value_objects import EmailAddress


def _cadastrar() -> tuple[Ambiente, str]:
    amb = Ambiente()
    amb.caso_de_uso.execute(_comando())
    return amb, amb.email.sent[0].raw_token


def _confirmar(
    users: InMemoryUserRepository, tokens: FakeTokenService, clock: FixedClock | None = None
) -> ConfirmEmail:
    return ConfirmEmail(users=users, tokens=tokens, clock=clock or FixedClock())


def test_token_valido_ativa_a_conta() -> None:
    amb, token = _cadastrar()

    _confirmar(amb.users, amb.tokens).execute(token)

    usuario = amb.users.get_by_email(EmailAddress.parse("ana@exemplo.com"))
    assert usuario is not None
    assert usuario.status is UserStatus.ACTIVE


def test_token_reutilizado_e_recusado() -> None:
    amb, token = _cadastrar()
    confirmar = _confirmar(amb.users, amb.tokens)
    confirmar.execute(token)

    with pytest.raises(InvalidVerificationTokenError):
        confirmar.execute(token)


def test_token_desconhecido_e_recusado() -> None:
    amb, _ = _cadastrar()

    with pytest.raises(InvalidVerificationTokenError):
        _confirmar(amb.users, amb.tokens).execute("token-que-nao-existe")


def test_token_vencido_e_recusado() -> None:
    amb, token = _cadastrar()
    depois_de_25h = FixedClock(amb.clock.now() + timedelta(hours=25))

    with pytest.raises(ExpiredVerificationTokenError):
        _confirmar(amb.users, amb.tokens, depois_de_25h).execute(token)
