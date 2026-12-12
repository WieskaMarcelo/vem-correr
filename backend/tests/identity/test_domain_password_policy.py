"""Política de senha (RNF-01): mínimo de 10 caracteres."""

import pytest

from vem_correr.modules.identity.domain.errors import WeakPasswordError
from vem_correr.modules.identity.domain.password_policy import (
    MAX_PASSWORD_LENGTH,
    MIN_PASSWORD_LENGTH,
    validate_password,
)


def test_minimo_e_10_caracteres() -> None:
    assert MIN_PASSWORD_LENGTH == 10


def test_senha_com_9_caracteres_e_recusada() -> None:
    with pytest.raises(WeakPasswordError):
        validate_password("a" * 9)


def test_senha_com_10_caracteres_e_aceita() -> None:
    validate_password("a" * 10)


def test_senha_acima_do_maximo_e_recusada() -> None:
    with pytest.raises(WeakPasswordError):
        validate_password("a" * (MAX_PASSWORD_LENGTH + 1))
