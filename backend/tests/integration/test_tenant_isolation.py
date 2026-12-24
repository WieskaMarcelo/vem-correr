"""Isolamento entre organizações no banco (RNF-04, CA-14; ADR-0002, ADR-0006).

Suíte obrigatória: prova que a segunda camada (RLS) segura mesmo quando a
aplicação erra. Os dados de apoio são gravados pelo dono do banco, que não passa
pelo RLS, e lidos com o papel da API, que passa.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from sqlalchemy import Connection, Engine, func, insert, select, text, update
from sqlalchemy.exc import DBAPIError, ProgrammingError

from tests.integration.test_user_repository import _usuario
from vem_correr.db import assert_unprivileged
from vem_correr.modules.identity.domain.audit import AuditAction, AuditEvent
from vem_correr.modules.identity.domain.invitation import Invitation
from vem_correr.modules.identity.domain.organization import (
    Organization,
    OrganizationName,
    Role,
)
from vem_correr.modules.identity.domain.session import Session
from vem_correr.modules.identity.domain.value_objects import EmailAddress
from vem_correr.modules.identity.infrastructure.audit_log import SqlAlchemyAuditLog
from vem_correr.modules.identity.infrastructure.invitation_repository import (
    SqlAlchemyInvitationRepository,
)
from vem_correr.modules.identity.infrastructure.organization_repository import (
    SqlAlchemyOrganizationRepository,
)
from vem_correr.modules.identity.infrastructure.session_repository import (
    SqlAlchemySessionRepository,
)
from vem_correr.modules.identity.infrastructure.tables import (
    audit_events,
    memberships,
    organizations,
)
from vem_correr.modules.identity.infrastructure.tenant_context import (
    set_tenant_organization,
    set_tenant_user,
    set_tenant_user_email,
)
from vem_correr.modules.identity.infrastructure.user_repository import (
    SqlAlchemyUserRepository,
)

AGORA = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)

# Tabelas com organization_id que ficam sem RLS, cada uma com o motivo.
SEM_RLS_DE_PROPOSITO: set[str] = set()


@dataclass
class Cenario:
    ana: UUID
    bia: UUID
    org_ana: UUID
    org_bia: UUID


def _limpar(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE identity.invitations, identity.memberships, identity.organizations,"
                " identity.audit_events,"
                " identity.sessions, identity.consents, identity.users"
            )
        )


@pytest.fixture
def cenario(engine: Engine) -> Iterator[Cenario]:
    """Ana é Owner da organização dela; Bia, da dela. Gravado pelo dono do banco."""
    _limpar(engine)
    ids: dict[str, UUID] = {}
    with engine.begin() as conn:
        for nome in ("ana", "bia"):
            usuario = _usuario(f"{nome}@exemplo.com", token=f"token-{nome}")
            SqlAlchemyUserRepository(conn).add(usuario)
            org, dono = Organization.found(
                name=OrganizationName.parse(f"Assessoria {nome}"), founder_id=usuario.id, now=AGORA
            )
            SqlAlchemyOrganizationRepository(conn).add(org, dono)
            ids[nome], ids[f"org_{nome}"] = usuario.id, org.id
    yield Cenario(ids["ana"], ids["bia"], ids["org_ana"], ids["org_bia"])
    _limpar(engine)


def _conta(conn: Connection, tabela: str) -> int:
    return int(conn.execute(text(f"SELECT count(*) FROM identity.{tabela}")).scalar_one())  # noqa: S608


def test_papel_da_api_nao_e_superusuario_nem_ignora_rls_nem_e_dono(app_engine: Engine) -> None:
    with app_engine.connect() as conn:
        papel = conn.execute(
            text(
                "SELECT rolname, rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
            )
        ).one()
        tabelas_do_papel = conn.execute(
            text("SELECT count(*) FROM pg_tables WHERE tableowner = current_user")
        ).scalar_one()
    assert papel.rolname == "vem_correr_app"
    assert (papel.rolsuper, papel.rolbypassrls, tabelas_do_papel) == (False, False, 0)
    assert_unprivileged(app_engine)  # não levanta


def test_api_se_recusa_a_subir_com_papel_que_ignora_rls(engine: Engine) -> None:
    with pytest.raises(RuntimeError, match="ignora o RLS"):
        assert_unprivileged(engine)


def test_toda_tabela_com_organization_id_tem_rls(engine: Engine) -> None:
    with engine.connect() as conn:
        linhas = conn.execute(
            text(
                """
                SELECT c.relname, c.relrowsecurity
                FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = 'identity' AND c.relkind = 'r'
                  AND (c.relname = 'organizations' OR EXISTS (
                      SELECT 1 FROM information_schema.columns col
                      WHERE col.table_schema = 'identity' AND col.table_name = c.relname
                        AND col.column_name = 'organization_id'))
                """
            )
        ).all()
    sem_rls = {nome for nome, rls in linhas if not rls}
    assert {nome for nome, _ in linhas} >= {
        "organizations",
        "memberships",
        "invitations",
        "audit_events",
    }
    assert sem_rls == SEM_RLS_DE_PROPOSITO


def test_ca14_sem_contexto_nenhuma_linha_de_organizacao_volta(
    cenario: Cenario, app_engine: Engine
) -> None:
    with app_engine.connect() as conn:
        assert _conta(conn, "organizations") == 0
        assert _conta(conn, "memberships") == 0


def test_contexto_da_pessoa_mostra_so_os_vinculos_dela_mesmo_sem_filtro(
    cenario: Cenario, app_engine: Engine
) -> None:
    """Simula um bug: a consulta esquece o WHERE por usuário. O banco filtra mesmo assim."""
    with app_engine.begin() as conn:
        set_tenant_user(conn, cenario.ana)
        vinculos = conn.execute(select(memberships.c.user_id)).scalars().all()
        orgs = conn.execute(select(organizations.c.id)).scalars().all()
    assert vinculos == [cenario.ana]
    assert orgs == [cenario.org_ana]


def test_repositorio_nao_devolve_organizacao_alheia(cenario: Cenario, app_engine: Engine) -> None:
    with app_engine.begin() as conn:
        set_tenant_user(conn, cenario.ana)
        repo = SqlAlchemyOrganizationRepository(conn)
        # Mesmo pedindo pelos dados da Bia, o contexto é da Ana: nada volta.
        assert repo.list_for_user(cenario.bia) == []
        assert repo.get_for_member(cenario.org_bia, cenario.bia) is None
        [minha] = repo.list_for_user(cenario.ana)
    assert (minha.organization.id, minha.role) == (cenario.org_ana, Role.OWNER)


def test_contexto_nao_vaza_para_a_proxima_transacao_da_mesma_conexao(
    cenario: Cenario, app_engine: Engine
) -> None:
    with app_engine.connect() as conn:
        with conn.begin():
            set_tenant_organization(conn, cenario.org_ana)
            assert _conta(conn, "organizations") == 1
        with conn.begin():
            assert _conta(conn, "organizations") == 0


def test_nao_grava_em_outra_organizacao_que_nao_a_do_contexto(
    cenario: Cenario, app_engine: Engine
) -> None:
    with pytest.raises(ProgrammingError, match="row-level security"), app_engine.begin() as conn:
        set_tenant_organization(conn, cenario.org_ana)
        conn.execute(
            insert(memberships).values(
                id=uuid4(),
                organization_id=cenario.org_bia,
                user_id=cenario.ana,
                role=Role.OWNER.value,
                created_at=AGORA,
            )
        )


def test_nao_altera_organizacao_fora_do_contexto(cenario: Cenario, app_engine: Engine) -> None:
    with app_engine.begin() as conn:
        set_tenant_organization(conn, cenario.org_ana)
        resultado = conn.execute(
            update(organizations)
            .where(organizations.c.id == cenario.org_bia)
            .values(name="Invadida")
        )
    assert resultado.rowcount == 0


def test_rf15_api_nao_altera_nem_apaga_auditoria(app_engine: Engine) -> None:
    with pytest.raises(DBAPIError, match="permission denied"), app_engine.begin() as conn:
        conn.execute(update(audit_events).values(ip=None))
    with pytest.raises(DBAPIError, match="permission denied"), app_engine.begin() as conn:
        conn.execute(text("DELETE FROM identity.audit_events"))


def test_criar_organizacao_pelo_repositorio_e_ativar_na_sessao(
    connection: Connection,
) -> None:
    usuario = _usuario("caio@exemplo.com", token="token-caio")
    SqlAlchemyUserRepository(connection).add(usuario)
    set_tenant_user(connection, usuario.id)
    org, dono = Organization.found(
        name=OrganizationName.parse("Pace Certo"), founder_id=usuario.id, now=AGORA
    )
    repo = SqlAlchemyOrganizationRepository(connection)
    repo.add(org, dono)
    sessoes = SqlAlchemySessionRepository(connection)
    sessao = Session.open(user_id=usuario.id, token_hash="h-caio", now=AGORA)
    sessoes.add(sessao)
    sessao.active_organization_id = org.id
    sessoes.save(sessao)

    mine = repo.get_for_member(org.id, usuario.id)
    lida = sessoes.get_by_token_hash("h-caio")

    assert mine is not None
    assert (mine.organization.name.value, mine.role) == ("Pace Certo", Role.OWNER)
    assert lida is not None
    assert lida.active_organization_id == org.id
    total = connection.execute(select(func.count()).select_from(memberships)).scalar_one()
    assert total == 1


def test_convite_so_aparece_para_a_organizacao_ou_para_o_email_convidado(
    cenario: Cenario, engine: Engine, app_engine: Engine
) -> None:
    convite = Invitation.issue(
        organization_id=cenario.org_ana,
        email=EmailAddress.parse("caio@exemplo.com"),
        role=Role.ATHLETE,
        token_hash="hash-convite",
        invited_by=cenario.ana,
        now=AGORA,
    )
    with engine.begin() as conn:
        SqlAlchemyInvitationRepository(conn).add(convite)

    def enxerga(*, org: UUID | None = None, email: str | None = None) -> bool:
        with app_engine.begin() as conn:
            if org:
                set_tenant_organization(conn, org)
            if email:
                set_tenant_user_email(conn, email)
            achado = SqlAlchemyInvitationRepository(conn).get_by_token_hash("hash-convite")
        return achado is not None

    assert enxerga() is False  # CA-14
    assert enxerga(org=cenario.org_bia) is False
    assert enxerga(email="eva@exemplo.com") is False
    assert enxerga(org=cenario.org_ana) is True
    assert enxerga(email="caio@exemplo.com") is True


def test_rf15_auditoria_grava_sem_contexto_e_so_le_a_da_organizacao(
    cenario: Cenario, app_engine: Engine
) -> None:
    with app_engine.begin() as conn:
        # Login não tem organização: a gravação continua livre para a API.
        log = SqlAlchemyAuditLog(conn)
        log.record(AuditEvent(AuditAction.LOGIN_SUCCEEDED, AGORA, user_id=cenario.ana))
        for org in (cenario.org_ana, cenario.org_bia):
            log.record(AuditEvent(AuditAction.ORGANIZATION_CREATED, AGORA, organization_id=org))
        # CA-14: sem contexto, nada volta.
        assert _conta(conn, "audit_events") == 0
    with app_engine.begin() as conn:
        set_tenant_organization(conn, cenario.org_ana)
        # Simula o bug do WHERE esquecido: o banco filtra mesmo assim.
        lidas = conn.execute(select(audit_events.c.organization_id)).scalars().all()
        assert lidas == [cenario.org_ana]
        assert SqlAlchemyAuditLog(conn).recent(cenario.org_bia, limit=10) == []
