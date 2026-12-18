"""Sessões e tentativas de login em PostgreSQL (RF-02, RNF-02, RNF-03)."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import Connection

from tests.integration.test_user_repository import _usuario
from vem_correr.modules.identity.domain.session import Session
from vem_correr.modules.identity.infrastructure.session_repository import (
    SqlAlchemyLoginAttempts,
    SqlAlchemySessionRepository,
)
from vem_correr.modules.identity.infrastructure.user_repository import (
    SqlAlchemyUserRepository,
)

AGORA = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)


def _sessao(connection: Connection) -> Session:
    usuario = _usuario()
    SqlAlchemyUserRepository(connection).add(usuario)
    return Session.open(user_id=usuario.id, token_hash="sessao-hash", now=AGORA)


def test_grava_le_atualiza_e_apaga_sessao(connection: Connection) -> None:
    repo = SqlAlchemySessionRepository(connection)
    sessao = _sessao(connection)
    repo.add(sessao)

    lida = repo.get_by_token_hash("sessao-hash")
    assert lida is not None
    assert (lida.id, lida.user_id, lida.created_at) == (sessao.id, sessao.user_id, AGORA)

    lida.touch(AGORA + timedelta(days=1))
    repo.save(lida)
    relida = repo.get_by_token_hash("sessao-hash")
    assert relida is not None
    assert relida.last_seen_at == AGORA + timedelta(days=1)

    repo.delete(relida)
    assert repo.get_by_token_hash("sessao-hash") is None


def test_usuario_buscado_por_id(connection: Connection) -> None:
    repo = SqlAlchemyUserRepository(connection)
    usuario = _usuario()
    repo.add(usuario)
    lido = repo.get_by_id(usuario.id)
    assert lido is not None
    assert lido.email == usuario.email


def test_tentativas_registradas_filtradas_e_limpas(connection: Connection) -> None:
    tentativas = SqlAlchemyLoginAttempts(connection)
    tentativas.record_failure("ana@exemplo.com", at=AGORA - timedelta(minutes=20))
    tentativas.record_failure("ana@exemplo.com", at=AGORA - timedelta(minutes=1))
    tentativas.record_failure("bia@exemplo.com", at=AGORA)

    recentes = tentativas.recent_failures("ana@exemplo.com", since=AGORA - timedelta(minutes=15))
    assert recentes == [AGORA - timedelta(minutes=1)]

    tentativas.clear("ana@exemplo.com")
    assert tentativas.recent_failures("ana@exemplo.com", since=AGORA - timedelta(days=1)) == []
    assert len(tentativas.recent_failures("bia@exemplo.com", since=AGORA - timedelta(days=1))) == 1


def test_apagar_usuario_apaga_suas_sessoes(connection: Connection) -> None:
    from sqlalchemy import text

    repo = SqlAlchemySessionRepository(connection)
    sessao = _sessao(connection)
    repo.add(sessao)

    connection.execute(text("delete from identity.users where id = :id"), {"id": sessao.user_id})

    assert repo.get_by_token_hash("sessao-hash") is None


def test_apagar_todas_as_sessoes_de_um_usuario(connection: Connection) -> None:
    repo = SqlAlchemySessionRepository(connection)
    usuarios = SqlAlchemyUserRepository(connection)
    ana, bia = _usuario(), _usuario("bia@exemplo.com", token="token-bia")
    usuarios.add(ana)
    usuarios.add(bia)
    repo.add(Session.open(user_id=ana.id, token_hash="ana-1", now=AGORA))
    repo.add(Session.open(user_id=ana.id, token_hash="ana-2", now=AGORA))
    repo.add(Session.open(user_id=bia.id, token_hash="bia-1", now=AGORA))

    repo.delete_all_for_user(ana.id)

    assert repo.get_by_token_hash("ana-1") is None
    assert repo.get_by_token_hash("ana-2") is None
    assert repo.get_by_token_hash("bia-1") is not None
