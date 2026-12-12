"""Objetos de valor do domínio de identidade (RF-01)."""

import pytest

from vem_correr.modules.identity.domain.errors import InvalidEmailError, InvalidNameError
from vem_correr.modules.identity.domain.value_objects import EmailAddress, PersonName


def test_email_e_normalizado_para_minusculas_e_sem_espacos() -> None:
    assert EmailAddress.parse("  Ana.Silva@Exemplo.COM ").value == "ana.silva@exemplo.com"


def test_emails_iguais_apos_normalizacao_sao_iguais() -> None:
    assert EmailAddress.parse("ANA@exemplo.com") == EmailAddress.parse("ana@exemplo.com")


@pytest.mark.parametrize(
    "invalido",
    ["", "sem-arroba", "@exemplo.com", "ana@", "ana@exemplo", "ana silva@exemplo.com", "a@@b.com"],
)
def test_email_invalido_e_recusado(invalido: str) -> None:
    with pytest.raises(InvalidEmailError):
        EmailAddress.parse(invalido)


def test_email_acima_de_254_caracteres_e_recusado() -> None:
    with pytest.raises(InvalidEmailError):
        EmailAddress.parse("a" * 250 + "@x.com")


def test_nome_e_aparado() -> None:
    assert PersonName.parse("  Ana Silva  ").value == "Ana Silva"


@pytest.mark.parametrize("invalido", ["", "   ", "x" * 201])
def test_nome_vazio_ou_longo_demais_e_recusado(invalido: str) -> None:
    with pytest.raises(InvalidNameError):
        PersonName.parse(invalido)
