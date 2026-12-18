"""Organização e vínculo no domínio (RF-06; CA-07 e CA-08)."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from vem_correr.modules.identity.domain.errors import (
    InvalidOrganizationNameError,
    LastOwnerError,
)
from vem_correr.modules.identity.domain.organization import (
    Membership,
    Organization,
    OrganizationName,
    Role,
    ensure_an_owner_remains,
)

AGORA = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def test_quem_cria_a_organizacao_e_o_unico_owner() -> None:
    fundador = uuid4()
    org, vinculo = Organization.found(name="  Assessoria   Vem  ", founder_id=fundador, now=AGORA)

    assert org.name.value == "Assessoria Vem"
    assert vinculo == Membership(org.id, fundador, Role.OWNER, AGORA)


@pytest.mark.parametrize("nome", ["", "   ", "A", "x" * 121])
def test_nome_invalido_e_recusado(nome: str) -> None:
    with pytest.raises(InvalidOrganizationNameError):
        OrganizationName.parse(nome)


def test_nome_no_limite_e_aceito() -> None:
    assert OrganizationName.parse("AB").value == "AB"
    assert len(OrganizationName.parse("x" * 120).value) == 120


def _vinculo(role: Role, user_id: UUID | None = None) -> Membership:
    return Membership(uuid4(), user_id or uuid4(), role, AGORA)


@pytest.mark.parametrize("novo_papel", [None, Role.COACH, Role.ATHLETE])
def test_unico_owner_nao_sai_nem_se_rebaixa(novo_papel: Role | None) -> None:
    owner = _vinculo(Role.OWNER)
    with pytest.raises(LastOwnerError):
        ensure_an_owner_remains(
            [owner, _vinculo(Role.COACH)], user_id=owner.user_id, new_role=novo_papel
        )


def test_com_outro_owner_pode_sair() -> None:
    owner = _vinculo(Role.OWNER)
    ensure_an_owner_remains([owner, _vinculo(Role.OWNER)], user_id=owner.user_id, new_role=None)


def test_owner_mantendo_o_papel_e_permitido() -> None:
    owner = _vinculo(Role.OWNER)
    ensure_an_owner_remains([owner], user_id=owner.user_id, new_role=Role.OWNER)


def test_remover_um_coach_nao_depende_de_owner_extra() -> None:
    owner, coach = _vinculo(Role.OWNER), _vinculo(Role.COACH)
    ensure_an_owner_remains([owner, coach], user_id=coach.user_id, new_role=None)
