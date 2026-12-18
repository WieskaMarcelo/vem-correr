"""Auditoria do módulo de identidade (RF-15, RNF-05; CA-06).

Ficam registrados login com sucesso e falha, bloqueio por excesso de tentativas,
pedido e conclusão de recuperação de senha. Cada registro tem quem, o quê,
quando e origem (IP). A organização entra com o RF-06.
"""

import pytest

from tests.identity.test_login import AmbienteLogin
from tests.identity.test_password_reset import NOVA_SENHA, AmbienteReset
from tests.identity.test_register_user import SENHA_BOA
from vem_correr.modules.identity.domain.audit import AuditAction, AuditEvent
from vem_correr.modules.identity.domain.errors import (
    InvalidCredentialsError,
    TooManyLoginAttemptsError,
)

IP = "203.0.113.7"


def _ultimo(amb: AmbienteLogin) -> AuditEvent:
    return amb.audit.events[-1]


def test_login_com_sucesso_e_auditado_com_quem_quando_e_ip() -> None:
    amb = AmbienteLogin()

    resultado = amb.login().execute("ana@exemplo.com", SENHA_BOA, ip=IP)

    evento = _ultimo(amb)
    assert evento.action is AuditAction.LOGIN_SUCCEEDED
    assert evento.user_id == resultado.user.id
    assert evento.occurred_at == amb.clock.now()
    assert evento.ip == IP
    assert evento.organization_id is None


def test_falha_de_login_e_auditada_com_o_usuario_quando_a_conta_existe() -> None:
    amb = AmbienteLogin()
    with pytest.raises(InvalidCredentialsError):
        amb.login().execute("ana@exemplo.com", "senha errada qualquer", ip=IP)

    evento = _ultimo(amb)
    assert evento.action is AuditAction.LOGIN_FAILED
    assert evento.user_id is not None


def test_falha_para_conta_inexistente_nao_guarda_o_email_digitado() -> None:
    amb = AmbienteLogin()
    with pytest.raises(InvalidCredentialsError):
        amb.login().execute("ninguem@exemplo.com", "senha errada qualquer", ip=IP)

    evento = _ultimo(amb)
    assert evento.action is AuditAction.LOGIN_FAILED
    assert evento.user_id is None
    assert "ninguem" not in repr(evento)  # minimização de dados (LGPD)


def test_ca06_bloqueio_fica_na_auditoria() -> None:
    amb = AmbienteLogin()
    for _ in range(5):
        with pytest.raises(InvalidCredentialsError):
            amb.login().execute("ana@exemplo.com", "senha errada qualquer", ip=IP)

    with pytest.raises(TooManyLoginAttemptsError):
        amb.login().execute("ana@exemplo.com", SENHA_BOA, ip=IP)

    assert amb.audit.actions()[-1] is AuditAction.LOGIN_BLOCKED
    assert _ultimo(amb).user_id is not None


def test_recuperacao_de_senha_e_auditada_nas_duas_pontas() -> None:
    amb = AmbienteReset()
    amb.pedir()
    amb.redefinir(amb.ultimo_link)

    assert amb.audit.actions()[-2:] == [
        AuditAction.RECOVERY_REQUESTED,
        AuditAction.RECOVERY_COMPLETED,
    ]
    assert all(e.user_id is not None for e in amb.audit.events[-2:])


def test_pedido_para_email_desconhecido_nao_gera_evento() -> None:
    amb = AmbienteReset()
    antes = len(amb.audit.events)

    amb.pedir("ninguem@exemplo.com")

    assert len(amb.audit.events) == antes


def test_nenhum_evento_guarda_senha_ou_token() -> None:
    amb = AmbienteReset()
    amb.pedir()
    link = amb.ultimo_link
    amb.redefinir(link)
    amb.login().execute("ana@exemplo.com", NOVA_SENHA, ip=IP)

    texto = repr(amb.audit.events)
    for segredo in (SENHA_BOA, NOVA_SENHA, link, "sha::"):
        assert segredo not in texto
