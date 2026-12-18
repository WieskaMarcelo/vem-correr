"""Organizações em PostgreSQL e isolamento por RLS (RF-06, RF-11, RNF-04; CA-14).

Todos os testes rodam no papel da aplicação (`vem_correr_app`), que não ignora a RLS.
"""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from sqlalchemy import Connection, Engine, func, insert, select, text
from sqlalchemy.exc import DBAPIError, ProgrammingError

from tests.integration.test_user_repository import _usuario
from vem_correr.db import APP_DB_ROLE
from vem_correr.modules.identity.domain.organization import Organization, Role
from vem_correr.modules.identity.infrastructure.organization_repository import (
    SqlAlchemyOrganizationRepository,
)
from vem_correr.modules.identity.infrastructure.tables import (
    audit_events,
    memberships,
    organizations,
)
from vem_correr.modules.identity.infrastructure.tenant_context import (
    set_active_organization,
)
from vem_correr.modules.identity.infrastructure.user_repository import (
    SqlAlchemyUserRepository,
)

AGORA = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def _pessoa(conn: Connection, email: str) -> UUID:
    usuario = _usuario(email=email, token=f"token-{email}")
    SqlAlchemyUserRepository(conn).add(usuario)
    return usuario.id


def _fundar(conn: Connection, nome: str, fundador: UUID) -> Organization:
    org, owner = Organization.found(name=nome, founder_id=fundador, now=AGORA)
    SqlAlchemyOrganizationRepository(conn).add(org, owner)
    return org


def _sem_contexto(conn: Connection) -> None:
    conn.execute(text("SELECT set_config('app.organization_id', '', true)"))
    conn.execute(text("SELECT set_config('app.user_id', '', true)"))


def _contar(conn: Connection) -> tuple[int, int]:
    orgs = conn.execute(select(func.count()).select_from(organizations)).scalar_one()
    vinculos = conn.execute(select(func.count()).select_from(memberships)).scalar_one()
    return orgs, vinculos


def test_grava_e_lista_as_organizacoes_do_usuario(app_connection: Connection) -> None:
    ana = _pessoa(app_connection, "ana@exemplo.com")
    bruno = _pessoa(app_connection, "bruno@exemplo.com")
    zeta = _fundar(app_connection, "Zeta Run", ana)
    alfa = _fundar(app_connection, "alfa corredores", ana)
    _fundar(app_connection, "Do Bruno", bruno)
    _sem_contexto(app_connection)

    lista = SqlAlchemyOrganizationRepository(app_connection).list_for_user(ana)

    assert [(o.id, o.name.value, m.role) for o, m in lista] == [
        (alfa.id, "alfa corredores", Role.OWNER),
        (zeta.id, "Zeta Run", Role.OWNER),
    ]


def test_ca14_sem_contexto_de_tenant_nenhuma_linha_volta(app_connection: Connection) -> None:
    ana = _pessoa(app_connection, "ana@exemplo.com")
    _fundar(app_connection, "Assessoria X", ana)
    _fundar(app_connection, "Assessoria Y", ana)

    _sem_contexto(app_connection)  # simula o bug: consulta sem definir o tenant

    assert _contar(app_connection) == (0, 0)


def test_com_tenant_ativo_so_os_dados_dele_aparecem(app_connection: Connection) -> None:
    ana = _pessoa(app_connection, "ana@exemplo.com")
    x = _fundar(app_connection, "Assessoria X", ana)
    _fundar(app_connection, "Assessoria Y", _pessoa(app_connection, "bia@exemplo.com"))
    _sem_contexto(app_connection)

    set_active_organization(app_connection, x.id)

    assert app_connection.execute(select(organizations.c.id)).scalars().all() == [x.id]
    assert app_connection.execute(select(memberships.c.organization_id)).scalars().all() == [x.id]


def test_nao_escreve_em_outro_tenant(app_connection: Connection) -> None:
    ana = _pessoa(app_connection, "ana@exemplo.com")
    y = _fundar(app_connection, "Assessoria Y", _pessoa(app_connection, "bia@exemplo.com"))
    x = _fundar(app_connection, "Assessoria X", ana)
    set_active_organization(app_connection, x.id)

    with pytest.raises(ProgrammingError, match="row-level security"):
        app_connection.execute(
            insert(memberships).values(
                organization_id=y.id, user_id=ana, role="owner", created_at=AGORA
            )
        )


def test_ve_so_os_proprios_vinculos_fora_do_tenant(app_connection: Connection) -> None:
    ana = _pessoa(app_connection, "ana@exemplo.com")
    bia = _pessoa(app_connection, "bia@exemplo.com")
    x = _fundar(app_connection, "Assessoria X", ana)
    _fundar(app_connection, "Assessoria Y", bia)
    _sem_contexto(app_connection)
    app_connection.execute(text("SELECT set_config('app.user_id', :v, true)"), {"v": str(ana)})

    assert app_connection.execute(select(organizations.c.id)).scalars().all() == [x.id]
    assert app_connection.execute(select(memberships.c.user_id)).scalars().all() == [ana]


@pytest.mark.parametrize(
    "comando",
    [
        "SELECT * FROM identity.audit_events",
        "UPDATE identity.audit_events SET ip = NULL",
        "DELETE FROM identity.audit_events",
    ],
)
def test_auditoria_e_so_de_inclusao_para_a_aplicacao(
    app_connection: Connection, comando: str
) -> None:
    app_connection.execute(
        insert(audit_events).values(id=uuid4(), action="login_failed", occurred_at=AGORA)
    )
    with pytest.raises(DBAPIError, match="permission denied"):
        app_connection.execute(text(comando))


def test_engine_da_aplicacao_usa_papel_sem_privilegios(app_engine: Engine) -> None:
    with app_engine.connect() as conn:
        papel = conn.execute(text("SELECT current_user")).scalar_one()
        atributos = conn.execute(
            text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
        ).one()
    assert papel == APP_DB_ROLE
    assert tuple(atributos) == (False, False)


def test_contexto_nao_vaza_entre_transacoes_do_pool(app_engine: Engine) -> None:
    with app_engine.begin() as conn:
        set_active_organization(conn, uuid4())
    with app_engine.connect() as conn:
        valor = conn.execute(
            text("SELECT current_setting('app.organization_id', true)")
        ).scalar_one()
        papel = conn.execute(text("SELECT current_user")).scalar_one()
    assert valor in (None, "")
    assert papel == APP_DB_ROLE


# audit_events guarda organization_id como referência, mas é registro da plataforma:
# a aplicação só insere (sem leitura), então a RLS não protegeria nada ali (ADR-0006).
_SEM_RLS_POR_DECISAO = {"audit_events"}


def test_toda_tabela_de_tenant_tem_rls_forcada(engine: Engine) -> None:
    """Guarda da ADR-0002: tabela nova com organization_id sem RLS quebra o CI."""
    with engine.connect() as conn:
        linhas = conn.execute(
            text(
                """
                SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
                FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE c.relkind = 'r' AND n.nspname NOT IN ('pg_catalog', 'information_schema')
                  AND (c.relname = 'organizations' OR EXISTS (
                      SELECT 1 FROM pg_attribute a
                      WHERE a.attrelid = c.oid AND a.attname = 'organization_id'
                        AND NOT a.attisdropped))
                """
            )
        ).all()
    sem_rls = {
        nome
        for nome, rls, forcada in linhas
        if not (rls and forcada) and nome not in _SEM_RLS_POR_DECISAO
    }
    assert {nome for nome, _, _ in linhas} >= {"organizations", "memberships"}
    assert sem_rls == set()
