"""Organização e vínculo (RF-06, CA-07)."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from vem_correr.modules.identity.domain.errors import (
    ActionNotAllowedError,
    InvalidOrganizationNameError,
    LastOwnerError,
)
from vem_correr.modules.identity.domain.organization import (
    Organization,
    OrganizationName,
    OrganizationStatus,
    Role,
    ensure_an_owner_remains,
    ensure_can_manage_members,
    visible_member_roles,
)

AGORA = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def test_nome_da_organizacao_remove_espacos_nas_pontas() -> None:
    assert OrganizationName.parse("  Assessoria Pace Certo  ").value == "Assessoria Pace Certo"


@pytest.mark.parametrize("bruto", ["", "   ", "A", "x" * 121])
def test_nome_da_organizacao_precisa_ter_de_2_a_120_caracteres(bruto: str) -> None:
    with pytest.raises(InvalidOrganizationNameError):
        OrganizationName.parse(bruto)


def test_quem_funda_a_organizacao_vira_o_unico_owner() -> None:
    fundador = uuid4()

    organizacao, vinculo = Organization.found(
        name=OrganizationName.parse("Pace Certo"), founder_id=fundador, now=AGORA
    )

    assert organizacao.status is OrganizationStatus.ACTIVE
    assert organizacao.created_at == AGORA
    assert vinculo.organization_id == organizacao.id
    assert vinculo.user_id == fundador
    assert vinculo.role is Role.OWNER
    assert vinculo.created_at == AGORA


def test_cada_fundacao_gera_um_id_novo() -> None:
    nome = OrganizationName.parse("Pace Certo")
    primeira, _ = Organization.found(name=nome, founder_id=uuid4(), now=AGORA)
    segunda, _ = Organization.found(name=nome, founder_id=uuid4(), now=AGORA)
    assert primeira.id != segunda.id


@pytest.mark.parametrize(
    ("papel", "pode"), [(Role.OWNER, True), (Role.COACH, False), (Role.ATHLETE, False)]
)
def test_rf10_so_owner_gerencia_membros(papel: Role, pode: bool) -> None:
    if pode:
        ensure_can_manage_members(papel)
    else:
        with pytest.raises(ActionNotAllowedError):
            ensure_can_manage_members(papel)


def test_rf10_quem_ve_quais_membros() -> None:
    assert visible_member_roles(Role.OWNER) == frozenset(Role)
    assert visible_member_roles(Role.COACH) == frozenset({Role.ATHLETE})
    with pytest.raises(ActionNotAllowedError):
        visible_member_roles(Role.ATHLETE)


def test_ca08_nao_deixa_a_organizacao_sem_owner() -> None:
    with pytest.raises(LastOwnerError):
        ensure_an_owner_remains(owners=1, losing_owner=True)
    ensure_an_owner_remains(owners=2, losing_owner=True)
    ensure_an_owner_remains(owners=1, losing_owner=False)
